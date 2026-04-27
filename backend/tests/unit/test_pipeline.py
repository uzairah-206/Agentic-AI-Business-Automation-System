"""
backend/tests/unit/test_pipeline.py

Unit tests for the ML pipeline tasks:
  - ingest_data
  - preprocess_data
  - train_model
  - evaluate_model

MLflow tracking and Prefect contexts are mocked so tests
run without any external services.
"""

from __future__ import annotations

import json
import pickle
import shutil
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import pytest


# ── Fixtures ──────────────────────────────────────────────────


@pytest.fixture
def sample_csv(tmp_path) -> Path:
    """Create a sample CSV with a binary classification target."""
    df = pd.DataFrame({
        "feature_a": np.random.uniform(0, 10, 100),
        "feature_b": np.random.uniform(-1, 1, 100),
        "feature_c": np.random.choice(["X", "Y", "Z"], 100),
        "target":    np.random.choice([0, 1], 100),
    })
    path = tmp_path / "sample.csv"
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def mock_prefect_logger():
    """Mock Prefect's get_run_logger to return stdlib logger."""
    import logging
    with patch("prefect.get_run_logger", return_value=logging.getLogger("test")):
        yield


# ── Ingest tests ──────────────────────────────────────────────


class TestIngestData:
    def test_ingest_csv(self, sample_csv, tmp_path, mock_prefect_logger):
        from backend.app.pipelines.ingest import ingest_data

        with patch("backend.app.pipelines.ingest.RAW_DATA_DIR", tmp_path / "raw"):
            result = ingest_data.fn(
                source_path=str(sample_csv),
                dataset_name="test_dataset",
            )

        assert result["dataset_name"] == "test_dataset"
        assert result["shape"] == [100, 4]
        assert "target" in result["columns"]
        assert result["file_hash"] != ""
        assert Path(result["raw_path"]).exists()

    def test_ingest_missing_file(self, mock_prefect_logger):
        from backend.app.pipelines.ingest import ingest_data

        with pytest.raises(FileNotFoundError):
            ingest_data.fn(source_path="/nonexistent/data.csv")

    def test_ingest_returns_hash(self, sample_csv, tmp_path, mock_prefect_logger):
        from backend.app.pipelines.ingest import ingest_data

        with patch("backend.app.pipelines.ingest.RAW_DATA_DIR", tmp_path / "raw"):
            result1 = ingest_data.fn(str(sample_csv), dataset_name="ds")
            result2 = ingest_data.fn(str(sample_csv), dataset_name="ds")

        # Same file → same hash
        assert result1["file_hash"] == result2["file_hash"]


# ── Preprocess tests ──────────────────────────────────────────


class TestPreprocessData:
    @pytest.fixture
    def ingestion_meta(self, sample_csv, tmp_path, mock_prefect_logger):
        from backend.app.pipelines.ingest import ingest_data
        raw_dir = tmp_path / "raw"
        with patch("backend.app.pipelines.ingest.RAW_DATA_DIR", raw_dir):
            return ingest_data.fn(str(sample_csv), dataset_name="test")

    def test_preprocess_produces_arrays(
        self, ingestion_meta, tmp_path, mock_prefect_logger
    ):
        from backend.app.pipelines.preprocess import preprocess_data

        proc_dir = tmp_path / "processed"
        art_dir = tmp_path / "artifacts"
        with (
            patch("backend.app.pipelines.preprocess.PROCESSED_DATA_DIR", proc_dir),
            patch("backend.app.pipelines.preprocess.ARTIFACTS_DIR", art_dir),
        ):
            result = preprocess_data.fn(
                ingestion_metadata=ingestion_meta,
                target_column="target",
                test_size=0.2,
            )

        assert Path(result["X_train_path"]).exists()
        assert Path(result["X_test_path"]).exists()
        assert Path(result["y_train_path"]).exists()
        assert Path(result["y_test_path"]).exists()
        assert Path(result["transformer_path"]).exists()

        X_train = np.load(result["X_train_path"])
        assert X_train.shape[0] == result["train_rows"]

    def test_preprocess_detects_task_type(
        self, ingestion_meta, tmp_path, mock_prefect_logger
    ):
        from backend.app.pipelines.preprocess import preprocess_data

        proc_dir = tmp_path / "processed"
        art_dir = tmp_path / "artifacts"
        with (
            patch("backend.app.pipelines.preprocess.PROCESSED_DATA_DIR", proc_dir),
            patch("backend.app.pipelines.preprocess.ARTIFACTS_DIR", art_dir),
        ):
            result = preprocess_data.fn(
                ingestion_metadata=ingestion_meta,
                target_column="target",
            )

        assert result["task_type"] in ("classification", "regression")

    def test_preprocess_feature_names(
        self, ingestion_meta, tmp_path, mock_prefect_logger
    ):
        from backend.app.pipelines.preprocess import preprocess_data

        proc_dir = tmp_path / "processed"
        art_dir = tmp_path / "artifacts"
        with (
            patch("backend.app.pipelines.preprocess.PROCESSED_DATA_DIR", proc_dir),
            patch("backend.app.pipelines.preprocess.ARTIFACTS_DIR", art_dir),
        ):
            result = preprocess_data.fn(
                ingestion_metadata=ingestion_meta,
                target_column="target",
            )

        assert len(result["feature_names"]) > 0


# ── Train tests ───────────────────────────────────────────────


class TestTrainModel:
    @pytest.fixture
    def preprocessing_meta(self, sample_csv, tmp_path, mock_prefect_logger):
        from backend.app.pipelines.ingest import ingest_data
        from backend.app.pipelines.preprocess import preprocess_data

        raw_dir = tmp_path / "raw"
        proc_dir = tmp_path / "processed"
        art_dir = tmp_path / "artifacts"

        with patch("backend.app.pipelines.ingest.RAW_DATA_DIR", raw_dir):
            ing = ingest_data.fn(str(sample_csv), dataset_name="test")

        with (
            patch("backend.app.pipelines.preprocess.PROCESSED_DATA_DIR", proc_dir),
            patch("backend.app.pipelines.preprocess.ARTIFACTS_DIR", art_dir),
        ):
            return preprocess_data.fn(
                ingestion_metadata=ing,
                target_column="target",
            )

    def test_train_produces_model(
        self, preprocessing_meta, tmp_path, mock_prefect_logger
    ):
        from backend.app.pipelines.train import train_model

        with (
            patch("mlflow.set_tracking_uri"),
            patch("mlflow.set_experiment"),
            patch("mlflow.start_run") as mock_run,
            patch("mlflow.log_params"),
            patch("mlflow.log_metrics"),
            patch("mlflow.sklearn.log_model"),
            patch("backend.app.pipelines.train.MODELS_DIR", tmp_path / "models"),
        ):
            mock_run.return_value.__enter__ = MagicMock(
                return_value=MagicMock(info=MagicMock(run_id="test-run-123"))
            )
            mock_run.return_value.__exit__ = MagicMock(return_value=False)

            result = train_model.fn(
                preprocessing_metadata=preprocessing_meta,
                model_type="logistic_regression",
                experiment_name="test-exp",
            )

        assert result["train_score"] >= 0.0
        assert Path(result["model_path"]).exists()

    def test_invalid_model_type_raises(
        self, preprocessing_meta, mock_prefect_logger
    ):
        from backend.app.pipelines.train import train_model

        with (
            patch("mlflow.set_tracking_uri"),
            patch("mlflow.set_experiment"),
        ):
            with pytest.raises(ValueError, match="Unknown model"):
                train_model.fn(
                    preprocessing_metadata=preprocessing_meta,
                    model_type="nonexistent_model",
                )
