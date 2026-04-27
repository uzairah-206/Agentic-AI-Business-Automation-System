"""
backend/app/tools/data_analysis.py

LangChain tool: DataFrame statistical analysis using Pandas.
Accepts a JSON input specifying a file path and analysis type.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
from langchain.tools import tool

from backend.app.core.config import get_settings
from backend.app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


def _safe_load_dataframe(file_path: str) -> pd.DataFrame:
    """Load a CSV or Excel file into a DataFrame with error handling."""
    path = Path(settings.upload_dir) / Path(file_path).name
    if not path.exists():
        # Try absolute path
        path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path)
    elif suffix in (".xlsx", ".xls"):
        return pd.read_excel(path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")


def _run_data_analysis(input_json: str) -> str:
    """
    Perform statistical analysis on a dataset.

    Input JSON fields:
        file_path (str): path to CSV/Excel file
        analysis_type (str): one of
            'summary' | 'correlation' | 'missing' |
            'head' | 'describe' | 'value_counts'
        column (str, optional): column name for value_counts

    Returns:
        A JSON string with the analysis results.
    """
    try:
        params: dict[str, Any] = json.loads(input_json)
    except json.JSONDecodeError as exc:
        return json.dumps({"error": f"Invalid JSON input: {exc}"})

    file_path: str = params.get("file_path", "")
    analysis_type: str = params.get("analysis_type", "summary")
    column: str | None = params.get("column")

    if not file_path:
        return json.dumps({"error": "file_path is required"})

    try:
        df = _safe_load_dataframe(file_path)
        logger.info(
            "tool.data_analysis",
            file=file_path,
            rows=len(df),
            cols=len(df.columns),
            analysis=analysis_type,
        )
    except Exception as exc:
        return json.dumps({"error": f"Failed to load file: {exc}"})

    try:
        if analysis_type == "summary":
            result = {
                "shape": list(df.shape),
                "columns": list(df.columns),
                "dtypes": df.dtypes.astype(str).to_dict(),
                "null_counts": df.isnull().sum().to_dict(),
                "memory_usage_kb": round(df.memory_usage(deep=True).sum() / 1024, 2),
            }
        elif analysis_type == "describe":
            result = df.describe(include="all").fillna("").to_dict()
        elif analysis_type == "correlation":
            numeric_df = df.select_dtypes(include="number")
            result = numeric_df.corr().round(4).fillna(0).to_dict()
        elif analysis_type == "missing":
            missing = df.isnull().sum()
            pct = (df.isnull().mean() * 100).round(2)
            result = {
                "missing_counts": missing.to_dict(),
                "missing_pct": pct.to_dict(),
                "total_missing": int(missing.sum()),
            }
        elif analysis_type == "head":
            n: int = params.get("n", 5)
            result = df.head(n).fillna("").to_dict(orient="records")
        elif analysis_type == "value_counts":
            if not column:
                return json.dumps({"error": "column is required for value_counts"})
            if column not in df.columns:
                return json.dumps({"error": f"Column '{column}' not found"})
            result = df[column].value_counts().head(20).to_dict()
        else:
            return json.dumps({"error": f"Unknown analysis_type: '{analysis_type}'"})

        return json.dumps({"analysis_type": analysis_type, "result": result})

    except Exception as exc:
        logger.error("tool.data_analysis_failed", error=str(exc))
        return json.dumps({"error": f"Analysis failed: {exc}"})


@tool
def data_analysis_tool(input_json: str) -> str:
    """
    Analyse a CSV or Excel dataset.

    Input: JSON string with keys:
      - file_path (str): path to the uploaded dataset
      - analysis_type (str): 'summary' | 'describe' | 'correlation' |
                              'missing' | 'head' | 'value_counts'
      - column (str, optional): column for 'value_counts'
      - n (int, optional): number of rows for 'head' (default 5)

    Output: JSON string with analysis results.
    """
    return _run_data_analysis(input_json)
