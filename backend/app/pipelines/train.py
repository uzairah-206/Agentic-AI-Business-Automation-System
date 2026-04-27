"""
backend/app/pipelines/train.py

Prefect task: Model training with MLflow experiment tracking.
Trains a scikit-learn model, logs all parameters/metrics/artifacts.
"""

from __future__ import annotations

import pickle
import time
from pathlib import Path
from typing import Any

import mlflow
import mlflow.sklearn
import numpy as np
from prefect import get_run_logger, task
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.svm import SVC, SVR

from backend.app.core.config import get_settings

settings = get_settings()
MODELS_DIR = Path("./models")

# ── Model Registry ────────────────────────────────────────────

CLASSIFIER_MAP: dict[str, Any] = {
    "logistic_regression": LogisticRegression(max_iter=1000, random_state=42),
    "gradient_boosting":   GradientBoostingClassifier(n_estimators=100, random_state=42),
    "svm":                 SVC(probability=True, random_state=42),
}

REGRESSOR_MAP: dict[str, Any] = {
    "ridge":             Ridge(alpha=1.0),
    "gradient_boosting": GradientBoostingRegressor(n_estimators=100, random_state=42),
    "svr":               SVR(kernel="rbf"),
}


def _get_model(task_type: str, model_type: str) -> Any:
    registry = CLASSIFIER_MAP if task_type == "classification" else REGRESSOR_MAP
    if model_type not in registry:
        available = list(registry.keys())
        raise ValueError(
            f"Unknown model '{model_type}' for task '{task_type}'. "
            f"Available: {available}"
        )
    return registry[model_type]


@task(
    name="model-training",
    description="Train an ML model and log to MLflow.",
    retries=1,
    retry_delay_seconds=10,
    tags=["ml", "training"],
)
def train_model(
    preprocessing_metadata: dict[str, Any],
    model_type: str = "gradient_boosting",
    experiment_name: str | None = None,
    extra_params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Train a scikit-learn model on pre-processed data.

    Parameters
    ----------
    preprocessing_metadata:
        Output dict from the preprocess_data task.
    model_type:
        Key into CLASSIFIER_MAP or REGRESSOR_MAP.
    experiment_name:
        MLflow experiment name (falls back to settings).
    extra_params:
        Additional hyperparameters to set on the model via set_params().

    Returns
    -------
    dict with run_id, model_uri, model_path, training metrics.
    """
    logger = get_run_logger()

    task_type: str     = preprocessing_metadata["task_type"]
    dataset_name: str  = preprocessing_metadata["dataset_name"]
    feature_names: list[str] = preprocessing_metadata["feature_names"]

    # ── Load preprocessed arrays ──────────────────────────────
    X_train = np.load(preprocessing_metadata["X_train_path"])
    y_train = np.load(preprocessing_metadata["y_train_path"])
    logger.info(f"Training on {X_train.shape[0]} samples, {X_train.shape[1]} features")

    # ── Prepare model ─────────────────────────────────────────
    model = _get_model(task_type, model_type)
    if extra_params:
        model.set_params(**extra_params)

    model_params = model.get_params()
    logger.info(f"Model: {model.__class__.__name__}, params={model_params}")

    # ── MLflow experiment ─────────────────────────────────────
    exp_name = experiment_name or settings.mlflow_experiment_name
    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
    mlflow.set_experiment(exp_name)

    with mlflow.start_run(run_name=f"{dataset_name}_{model_type}") as run:
        run_id = run.info.run_id

        # Log params
        mlflow.log_params({
            "model_type":    model_type,
            "task_type":     task_type,
            "dataset":       dataset_name,
            "train_rows":    preprocessing_metadata["train_rows"],
            "n_features":    preprocessing_metadata["n_features"],
            "target_column": preprocessing_metadata["target_column"],
            **{f"model_{k}": str(v) for k, v in model_params.items()},
        })

        # ── Train ─────────────────────────────────────────────
        start_ts = time.monotonic()
        model.fit(X_train, y_train)
        train_duration = round((time.monotonic() - start_ts) * 1000, 2)

        # Quick train-set score
        train_score = float(model.score(X_train, y_train))
        mlflow.log_metrics({
            "train_score":       train_score,
            "train_duration_ms": train_duration,
        })

        logger.info(
            f"Training complete in {train_duration} ms. "
            f"Train score: {train_score:.4f}"
        )

        # ── Persist model ─────────────────────────────────────
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        local_model_path = MODELS_DIR / f"{dataset_name}_{model_type}.pkl"
        with open(local_model_path, "wb") as f:
            pickle.dump(model, f)

        # Set feature names on model for later retrieval
        if hasattr(model, "feature_names_in_") is False:
            try:
                model.feature_names_in_ = np.array(feature_names)
            except Exception:
                pass

        # Log model to MLflow
        mlflow.sklearn.log_model(
            sk_model=model,
            artifact_path="model",
            registered_model_name=f"{dataset_name}_{model_type}",
            input_example=X_train[:5],
        )

        # Log feature names as artifact
        feature_names_path = MODELS_DIR / "feature_names.txt"
        feature_names_path.write_text("\n".join(feature_names))
        mlflow.log_artifact(str(feature_names_path), artifact_path="metadata")

        model_uri = f"runs:/{run_id}/model"
        logger.info(f"Model logged to MLflow: {model_uri}")

    return {
        "run_id":          run_id,
        "experiment_name": exp_name,
        "model_uri":       model_uri,
        "model_path":      str(local_model_path),
        "model_type":      model_type,
        "task_type":       task_type,
        "dataset_name":    dataset_name,
        "train_score":     train_score,
        "train_duration_ms": train_duration,
        "feature_names":   feature_names,
    }
