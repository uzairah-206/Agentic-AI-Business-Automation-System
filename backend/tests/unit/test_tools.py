"""
backend/tests/unit/test_tools.py

Unit tests for all agent tools.
File I/O is performed against actual temp files.
HTTP calls to the external API tool are mocked.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest


# ── Helpers ───────────────────────────────────────────────────


def _write_csv(path: Path, rows: int = 20) -> Path:
    """Write a small CSV fixture to *path* and return it."""
    df = pd.DataFrame({
        "id":       range(rows),
        "category": ["A", "B"] * (rows // 2),
        "value":    [float(i * 1.5) for i in range(rows)],
        "label":    ["yes" if i % 3 == 0 else "no" for i in range(rows)],
    })
    df.to_csv(path, index=False)
    return path


# ── DataAnalysisTool tests ────────────────────────────────────


class TestDataAnalysisTool:
    """Tests for backend.app.tools.data_analysis._run_data_analysis"""

    @pytest.fixture(autouse=True)
    def csv_file(self, tmp_path, monkeypatch):
        """Create a temp CSV and patch UPLOAD_DIR to point at tmp_path."""
        self.csv_path = _write_csv(tmp_path / "test.csv")
        monkeypatch.setattr(
            "backend.app.tools.data_analysis.settings",
            MagicMock(upload_dir=tmp_path),
        )

    def _call(self, **kwargs) -> dict:
        from backend.app.tools.data_analysis import _run_data_analysis
        return json.loads(_run_data_analysis(json.dumps(kwargs)))

    def test_summary(self):
        result = self._call(file_path=str(self.csv_path), analysis_type="summary")
        assert "result" in result
        assert result["result"]["shape"][0] == 20
        assert "id" in result["result"]["columns"]

    def test_describe(self):
        result = self._call(file_path=str(self.csv_path), analysis_type="describe")
        assert "result" in result

    def test_missing(self):
        result = self._call(file_path=str(self.csv_path), analysis_type="missing")
        assert "result" in result
        assert "total_missing" in result["result"]
        assert result["result"]["total_missing"] == 0

    def test_correlation(self):
        result = self._call(file_path=str(self.csv_path), analysis_type="correlation")
        assert "result" in result

    def test_head(self):
        result = self._call(file_path=str(self.csv_path), analysis_type="head", n=3)
        assert "result" in result
        assert len(result["result"]) == 3

    def test_value_counts(self):
        result = self._call(
            file_path=str(self.csv_path),
            analysis_type="value_counts",
            column="category",
        )
        assert "result" in result
        assert "A" in result["result"]
        assert "B" in result["result"]

    def test_value_counts_missing_column(self):
        result = self._call(
            file_path=str(self.csv_path),
            analysis_type="value_counts",
        )
        assert "error" in result

    def test_file_not_found(self):
        result = self._call(
            file_path="/nonexistent/path/file.csv",
            analysis_type="summary",
        )
        assert "error" in result

    def test_invalid_json_input(self):
        from backend.app.tools.data_analysis import _run_data_analysis
        result = json.loads(_run_data_analysis("not valid json"))
        assert "error" in result

    def test_missing_file_path(self):
        result = self._call(analysis_type="summary")
        assert "error" in result

    def test_unknown_analysis_type(self):
        result = self._call(
            file_path=str(self.csv_path),
            analysis_type="nonexistent_type",
        )
        assert "error" in result


# ── CSVReaderTool tests ───────────────────────────────────────


class TestCSVReaderTool:
    @pytest.fixture(autouse=True)
    def csv_file(self, tmp_path, monkeypatch):
        self.csv_path = _write_csv(tmp_path / "data.csv", rows=30)
        monkeypatch.setattr(
            "backend.app.tools.csv_reader.settings",
            MagicMock(upload_dir=tmp_path),
        )

    def _call(self, **kwargs) -> dict:
        from backend.app.tools.csv_reader import _run_csv_reader
        return json.loads(_run_csv_reader(json.dumps(kwargs)))

    def test_basic_read(self):
        result = self._call(file_path=str(self.csv_path))
        assert "columns" in result
        assert "preview" in result
        assert result["shape"][0] == 30

    def test_preview_rows_count(self):
        result = self._call(file_path=str(self.csv_path), preview_rows=5)
        assert len(result["preview"]) == 5

    def test_column_info(self):
        result = self._call(file_path=str(self.csv_path))
        col_names = [c["name"] for c in result["columns"]]
        assert "id" in col_names
        assert "value" in col_names

    def test_file_not_found(self):
        result = self._call(file_path="/no/such/file.csv")
        assert "error" in result

    def test_missing_file_path(self):
        result = self._call()
        assert "error" in result


# ── ExternalAPITool tests ─────────────────────────────────────


class TestExternalAPITool:
    def _call(self, **kwargs) -> dict:
        from backend.app.tools.external_api import _run_external_api
        return json.loads(_run_external_api(json.dumps(kwargs)))

    def test_missing_url(self):
        result = self._call(method="GET")
        assert "error" in result

    def test_invalid_scheme(self):
        result = self._call(url="ftp://example.com/resource")
        assert "error" in result

    def test_invalid_method(self):
        result = self._call(url="https://example.com", method="TRACE")
        assert "error" in result

    def test_invalid_json(self):
        from backend.app.tools.external_api import _run_external_api
        result = json.loads(_run_external_api("{bad json"))
        assert "error" in result

    @patch("backend.app.tools.external_api.httpx.Client")
    def test_successful_get(self, mock_client_cls):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.url = "https://api.example.com/data"
        mock_resp.json.return_value = {"key": "value"}
        mock_client_cls.return_value.__enter__.return_value.request.return_value = mock_resp

        result = self._call(url="https://api.example.com/data", method="GET")
        assert result["status_code"] == 200
        assert result["response"]["key"] == "value"

    @patch("backend.app.tools.external_api.httpx.Client")
    def test_timeout_returns_error(self, mock_client_cls):
        import httpx
        mock_client_cls.return_value.__enter__.return_value.request.side_effect = (
            httpx.TimeoutException("timed out")
        )

        result = self._call(url="https://slow.example.com", timeout=0.001)
        assert "error" in result
        assert "attempts" in result["error"]

    @patch("backend.app.tools.external_api.httpx.Client")
    def test_post_with_body(self, mock_client_cls):
        mock_resp = MagicMock()
        mock_resp.status_code = 201
        mock_resp.url = "https://api.example.com/items"
        mock_resp.json.return_value = {"id": 123}
        mock_client_cls.return_value.__enter__.return_value.request.return_value = mock_resp

        result = self._call(
            url="https://api.example.com/items",
            method="POST",
            body={"name": "test"},
        )
        assert result["status_code"] == 201
        assert result["response"]["id"] == 123


# ── conftest ──────────────────────────────────────────────────


@pytest.fixture
def tmp_csv(tmp_path) -> Path:
    """Shared fixture: a temporary CSV file."""
    return _write_csv(tmp_path / "shared.csv")
