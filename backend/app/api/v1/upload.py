"""
backend/app/api/v1/upload.py

POST /api/v1/upload — multipart file upload with metadata extraction.
"""

from __future__ import annotations

import shutil
import uuid
from pathlib import Path
from typing import Annotated

import aiofiles
import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import get_settings
from backend.app.core.exceptions import FileTooLargeError, InvalidFileError
from backend.app.core.logging import get_logger
from backend.app.core.security import generate_session_id
from backend.app.db.models import UploadedFile
from backend.app.db.session import get_db
from backend.app.schemas.agent import UploadResponse

router = APIRouter(tags=["Upload"])
logger = get_logger(__name__)
settings = get_settings()

ALLOWED_CONTENT_TYPES = {
    "text/csv",
    "application/csv",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "text/plain",
}

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".txt"}


def _validate_file(file: UploadFile) -> None:
    """Raise InvalidFileError if the upload is not an accepted file type."""
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise InvalidFileError(
            f"File extension '{suffix}' is not allowed. "
            f"Accepted: {sorted(ALLOWED_EXTENSIONS)}"
        )


async def _read_dataframe_metadata(path: Path) -> dict:
    """Extract row count, column count, and column names from a CSV/Excel file."""
    try:
        suffix = path.suffix.lower()
        if suffix == ".csv":
            df = pd.read_csv(path, nrows=0)  # just headers
            row_count = sum(1 for _ in open(path)) - 1  # rough count
        elif suffix in (".xlsx", ".xls"):
            df = pd.read_excel(path, nrows=0)
            row_count = len(pd.read_excel(path))
        else:
            return {}

        return {
            "row_count": row_count,
            "column_count": len(df.columns),
            "columns": list(df.columns),
        }
    except Exception as exc:
        logger.warning("upload.metadata_extraction_failed", error=str(exc))
        return {}


@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a dataset file",
    description=(
        "Upload a CSV or Excel file for analysis. "
        "The file is stored on the server and metadata is extracted."
    ),
)
async def upload_file(
    file: Annotated[UploadFile, File(description="CSV or Excel dataset file")],
    session_id: Annotated[str | None, Form()] = None,
    db: Annotated[AsyncSession, Depends(get_db)] = None,
) -> UploadResponse:
    """Accept a multipart file upload, store it, and return metadata."""
    if session_id is None:
        session_id = generate_session_id()

    # ── Validate file type ────────────────────────────────────
    _validate_file(file)

    # ── Check file size ───────────────────────────────────────
    # Read content to get size (can't rely on Content-Length)
    content = await file.read()
    file_size = len(content)

    if file_size > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail={
                "error_code": "FILE_TOO_LARGE",
                "message": (
                    f"File size {file_size / 1024 / 1024:.1f} MB exceeds "
                    f"the {settings.max_upload_size_mb} MB limit."
                ),
            },
        )

    # ── Build storage path ────────────────────────────────────
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    file_id = uuid.uuid4().hex
    original_filename = file.filename or "upload"
    suffix = Path(original_filename).suffix.lower()
    stored_filename = f"{file_id}{suffix}"
    stored_path = settings.upload_dir / stored_filename

    # ── Write file ────────────────────────────────────────────
    try:
        async with aiofiles.open(stored_path, "wb") as f:
            await f.write(content)
        logger.info(
            "upload.saved",
            file_id=file_id,
            original=original_filename,
            size_bytes=file_size,
            path=str(stored_path),
        )
    except Exception as exc:
        logger.error("upload.save_failed", error=str(exc))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": "UPLOAD_FAILED", "message": f"Failed to save file: {exc}"},
        )

    # ── Extract metadata ──────────────────────────────────────
    meta = await _read_dataframe_metadata(stored_path)

    # ── Persist to DB ─────────────────────────────────────────
    db_record = UploadedFile(
        id=uuid.UUID(file_id[:8] + "-" + file_id[8:12] + "-" + file_id[12:16] + "-" + file_id[16:20] + "-" + file_id[20:]),
        original_filename=original_filename,
        stored_path=str(stored_path),
        file_size_bytes=file_size,
        content_type=file.content_type or "application/octet-stream",
        row_count=meta.get("row_count"),
        column_count=meta.get("column_count"),
        columns=meta.get("columns"),
        upload_session_id=session_id,
    )
    db.add(db_record)

    return UploadResponse(
        file_id=file_id,
        original_filename=original_filename,
        stored_path=str(stored_path),
        file_size_bytes=file_size,
        content_type=file.content_type or "application/octet-stream",
        row_count=meta.get("row_count"),
        column_count=meta.get("column_count"),
        columns=meta.get("columns"),
        session_id=session_id,
        created_at=db_record.created_at if hasattr(db_record, "created_at") else __import__("datetime").datetime.utcnow(),
    )
