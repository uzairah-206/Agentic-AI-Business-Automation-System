"""
backend/app/services/ml_service.py

ML Service: Thin service layer over the MLflow model registry.
Used by the /predict route and by the ML prediction tool.
"""

from __future__ import annotations

import json
import pickle
import time
from pathlib import Path
from typing import Any

import numpy as np

from backend.app.core.config import get_settings
from backend.app.core.exceptions import ModelNotFoundError, MLPipelineError
from backend.app.core.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)

_model_cache: dict[str, Any] = {}


class MLService:
    """Service class for loading models and running predictions."""

    async def predict(
        self,
        model_name: str,
        model_version: str = "latest",
        features: dict[str, Any] | None = None,
        return_proba: bool = False,
    ) -> dict[str, Any]:
        """
        Run a prediction for the given model and feature dict.

        Returns dict with 'prediction', optional 'probabilities', 'confidence'.
        """
        if not features:
            raise MLPipelineError("features dict must be non-empty")

        start_ts = time.monotonic()
        model = self._load_model(model_name, model_version)

        if hasattr(model, "feature_names_in_"):
            feature_order = list(model.feature_names_in_)
            X = np.array([[features.get(f, 0) for f in feature_order]])
        else:
            X = np.array([list(features.values())])

        prediction = model.predict(X).tolist()
        latency_ms = round((time.monotonic() - start_ts) * 1000, 2)

        result: dict[str, Any] = {
            "prediction": prediction,
            "latency_ms": latency_ms,
        }

        if return_proba and hasattr(model, "predict_proba"):
            probabilities = model.predict_proba(X).tolist()
            result["probabilities"] = probabilities
            result["confidence"] = float(np.max(model.predict_proba(X)))

        logger.info(
            "ml_service.prediction",
            model=model_name,
            version=model_version,
            latency_ms=latency_ms,
        )
        return result

    def _load_model(self, model_name: str, model_version: str) -> Any:
        """Load from cache → MLflow → local pickle."""
        cache_key = f"{model_name}:{model_version}"
        if cache_key in _model_cache:
            return _model_cache[cache_key]

        # Try MLflow
        try:
            import mlflow.sklearn
            mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
            model_uri = f"models:/{model_name}/{model_version}"
            model = mlflow.sklearn.load_model(model_uri)
            _model_cache[cache_key] = model
            logger.info("ml_service.mlflow_loaded", model=model_name)
            return model
        except Exception:
            pass

        # Fallback: local pickle
        local = Path("./models") / f"{model_name}.pkl"
        if local.exists():
            with open(local, "rb") as f:
                model = pickle.load(f)
            _model_cache[cache_key] = model
            logger.info("ml_service.local_loaded", path=str(local))
            return model

        raise ModelNotFoundError(
            f"Model '{model_name}' not found in MLflow or ./models/"
        )
