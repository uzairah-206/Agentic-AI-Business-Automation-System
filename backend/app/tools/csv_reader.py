"""
backend/app/tools/csv_reader.py

LangChain tool: Read and preview CSV files.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from langchain.tools import tool

from backend.app.core.config import get_settings
from backend.app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


def _run_csv_reader(input_json: str) -> str:
    """
    Read a CSV file and return its structure and a preview.

    Input JSON fields:
        file_path (str): path to the CSV file
        preview_rows (int, optional): number of preview rows (default 10)

    Returns:
        JSON string with columns, dtypes, shape, and preview rows.
    """
    try:
        params = json.loads(input_json)
    except json.JSONDecodeError as exc:
        return json.dumps({"error": f"Invalid JSON: {exc}"})

    file_path: str = params.get("file_path", "")
    preview_rows: int = int(params.get("preview_rows", 10))

    if not file_path:
        return json.dumps({"error": "file_path is required"})

    # Resolve path within upload dir
    candidate = Path(settings.upload_dir) / Path(file_path).name
    if not candidate.exists():
        candidate = Path(file_path)
    if not candidate.exists():
        return json.dumps({"error": f"File not found: {file_path}"})

    try:
        df = pd.read_csv(candidate, nrows=max(preview_rows, 100))
        logger.info("tool.csv_reader", file=str(candidate), rows=len(df))

        # Build column info
        col_info = []
        for col in df.columns:
            col_info.append({
                "name": col,
                "dtype": str(df[col].dtype),
                "null_count": int(df[col].isnull().sum()),
                "sample_values": df[col].dropna().head(3).astype(str).tolist(),
            })

        preview = df.head(preview_rows).fillna("").to_dict(orient="records")

        return json.dumps({
            "file_path": str(candidate),
            "shape": list(df.shape),
            "columns": col_info,
            "preview": preview,
        })

    except Exception as exc:
        logger.error("tool.csv_reader_failed", error=str(exc))
        return json.dumps({"error": f"Failed to read CSV: {exc}"})


@tool
def csv_reader_tool(input_json: str) -> str:
    """
    Read a CSV file and return its structure and a row preview.

    Input: JSON string with keys:
      - file_path (str): path to the CSV file
      - preview_rows (int, optional): rows to preview (default 10)

    Output: JSON with columns info and sample rows.
    """
    return _run_csv_reader(input_json)
