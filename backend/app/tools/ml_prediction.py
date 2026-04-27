"""
backend/app/tools/ml_prediction.py

LangChain tool: Run an ML prediction using a registered scikit-learn model.
Models are loaded from MLflow Model Registry or a local path.
"""

from __future__ import annotations

import json
import os
import pickle
import time
from pathlib import Path
from typing import Any

import numpy as np
from langchain.tools import tool

from backend.app.core.config import get_settings
from backend.app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

# ── In-memory model cache ─────────────────────────────────────
_model_cache: dict[str, Any] = {}


def _load_model(model_name: str, model_version: str = "latest") -> Any:
    """
    Load a model from cache or MLflow registry.
    Falls back to a local pickle file for development.
    """
    cache_key = f"{model_name}:{model_version}"
    if cache_key in _model_cache:
        return _model_cache[cache_key]

    try:
        import mlflow.sklearn

        mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
        model_uri = f"models:/{model_name}/{model_version}"
        model = mlflow.sklearn.load_model(model_uri)
        _model_cache[cache_key] = model
        logger.info("ml_prediction.model_loaded", model=model_name, version=model_version)
        return model
    except Exception as mlflow_exc:
        logger.warning(
            "ml_prediction.mlflow_load_failed",
            error=str(mlflow_exc),
            fallback="local_pickle",
        )

    # Fallback: try local pickle in ./models/
    local_path = Path("./models") / f"{model_name}.pkl"
    if local_path.exists():
        with open(local_path, "rb") as f:
            model = pickle.load(f)
        _model_cache[cache_key] = model
        logger.info("ml_prediction.model_loaded_local", path=str(local_path))
        return model

    raise FileNotFoundError(
        f"Model '{model_name}' not found in MLflow registry or local ./models/"
    )


def _run_ml_prediction(input_json: str) -> str:
    """
    Run a prediction using a registered ML model.

    Input JSON fields:
        model_name (str): registered model name
        model_version (str, optional): model version (default 'latest')
        features (dict): feature name → value mapping
        return_proba (bool, optional): return class probabilities

    Returns:
        JSON with prediction result.
    """
    try:
        params: dict[str, Any] = json.loads(input_json)
    except json.JSONDecodeError as exc:
        return json.dumps({"error": f"Invalid JSON: {exc}"})

    model_name: str = params.get("model_name", "")
    model_version: str = str(params.get("model_version", "latest"))
    features: dict[str, Any] = params.get("features", {})
    return_proba: bool = params.get("return_proba", False)

    if not model_name:
        return json.dumps({"error": "model_name is required"})
    if not features:
        return json.dumps({"error": "features dict is required"})

    start = time.monotonic()
    try:
        model = _load_model(model_name, model_version)

        # Build feature array preserving feature order if model has feature_names_in_
        if hasattr(model, "feature_names_in_"):
            feature_order = list(model.feature_names_in_)
            X = np.array([[features.get(f, 0) for f in feature_order]])
        else:
            X = np.array([list(features.values())])

        prediction = model.predict(X)
        latency_ms = round((time.monotonic() - start) * 1000, 2)

        result: dict[str, Any] = {
            "model_name": model_name,
            "model_version": model_version,
            "prediction": prediction.tolist(),
            "latency_ms": latency_ms,
        }

        if return_proba and hasattr(model, "predict_proba"):
            probabilities = model.predict_proba(X)
            result["probabilities"] = probabilities.tolist()
            result["confidence"] = float(np.max(probabilities))

        logger.info(
            "ml_prediction.success",
            model=model_name,
            latency_ms=latency_ms,
        )
        return json.dumps(result)

    except FileNotFoundError as exc:
        return json.dumps({"error": str(exc)})
    except Exception as exc:
        logger.error("ml_prediction.failed", model=model_name, error=str(exc))
        return json.dumps({"error": f"Prediction failed: {exc}"})


@tool
def ml_prediction_tool(input_json: str) -> str:
    """
    Run an ML model prediction on provided feature values.

    Input: JSON string with keys:
      - model_name (str): name of the registered model
      - model_version (str, optional): version tag (default 'latest')
      - features (dict): feature_name → value
      - return_proba (bool, optional): also return class probabilities

    Output: JSON with prediction, optional probabilities, and latency.
    """
    return _run_ml_prediction(input_json)
