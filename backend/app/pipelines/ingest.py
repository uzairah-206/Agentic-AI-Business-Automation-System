"""
backend/app/pipelines/ingest.py

Prefect task: Data ingestion.
Reads raw data from a source path, validates it, and writes a
clean snapshot to the processed data directory.
"""

from __future__ import annotations

import hashlib
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd
from prefect import get_run_logger, task

from backend.app.core.config import get_settings

settings = get_settings()

RAW_DATA_DIR = Path("./data/raw")
PROCESSED_DATA_DIR = Path("./data/processed")


def _compute_file_hash(path: Path) -> str:
    """Return MD5 hex digest of a file for data versioning."""
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


@task(
    name="data-ingestion",
    description="Load and validate raw data from source.",
    retries=2,
    retry_delay_seconds=5,
    tags=["data", "ingestion"],
)
def ingest_data(
    source_path: str,
    dataset_name: str = "dataset",
) -> dict[str, Any]:
    """
    Ingest raw data from *source_path*.

    Steps:
    1. Read CSV / Excel file
    2. Basic schema validation (non-empty, reasonable shape)
    3. Copy raw file to RAW_DATA_DIR with timestamp
    4. Return metadata dict consumed by downstream tasks

    Returns:
        {
            "dataset_name": str,
            "raw_path": str,
            "file_hash": str,
            "shape": [rows, cols],
            "columns": list[str],
            "ingested_at": str (ISO),
        }
    """
    logger = get_run_logger()
    source = Path(source_path)

    if not source.exists():
        raise FileNotFoundError(f"Source file not found: {source_path}")

    logger.info(f"Ingesting data from: {source}")

    # ── Load ──────────────────────────────────────────────────
    suffix = source.suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(source)
    elif suffix in (".xlsx", ".xls"):
        df = pd.read_excel(source)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

    rows, cols = df.shape
    logger.info(f"Loaded data: {rows} rows × {cols} columns")

    # ── Validate ──────────────────────────────────────────────
    if rows == 0:
        raise ValueError("Dataset has zero rows — aborting ingestion.")
    if cols == 0:
        raise ValueError("Dataset has zero columns — aborting ingestion.")

    # ── Archive raw file ──────────────────────────────────────
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%S")
    raw_dest = RAW_DATA_DIR / f"{dataset_name}_{timestamp}{suffix}"
    shutil.copy2(source, raw_dest)

    file_hash = _compute_file_hash(raw_dest)
    logger.info(f"Raw file archived to: {raw_dest} (MD5={file_hash})")

    metadata: dict[str, Any] = {
        "dataset_name": dataset_name,
        "raw_path": str(raw_dest),
        "file_hash": file_hash,
        "shape": [rows, cols],
        "columns": list(df.columns),
        "ingested_at": datetime.utcnow().isoformat(),
        "suffix": suffix,
    }

    return metadata
