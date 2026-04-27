"""
backend/app/pipelines/evaluate.py

Prefect task: Model evaluation.
Computes full metrics on the test split and logs them to MLflow.
"""

from __future__ import annotations

import json
import pickle
from pathlib import Path
from typing import Any

import mlflow
import numpy as np
from prefect import get_run_logger, task
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)

from backend.app.core.config import get_settings

settings = get_settings()
ARTIFACTS_DIR = Path("./data/artifacts")


def _evaluate_classifier(
    model: Any,
    X_test: np.ndarray,
    y_test: np.ndarray,
    run_id: str,
    logger: Any,
) -> dict[str, Any]:
    """Compute classification metrics and log to the active MLflow run."""
    y_pred = model.predict(X_test)

    accuracy  = float(accuracy_score(y_test, y_pred))
    f1        = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))
    precision = float(precision_score(y_test, y_pred, average="weighted", zero_division=0))
    recall    = float(recall_score(y_test, y_pred, average="weighted", zero_division=0))

    metrics: dict[str, float] = {
        "test_accuracy":  accuracy,
        "test_f1":        f1,
        "test_precision": precision,
        "test_recall":    recall,
    }

    # AUC-ROC for binary problems
    if len(np.unique(y_test)) == 2 and hasattr(model, "predict_proba"):
        y_prob = model.predict_proba(X_test)[:, 1]
        roc_auc = float(roc_auc_score(y_test, y_prob))
        metrics["test_roc_auc"] = roc_auc

    mlflow.log_metrics(metrics)
    logger.info(f"Classification metrics: {metrics}")

    # Log classification report as artifact
    report = classification_report(y_test, y_pred, output_dict=False)
    report_path = ARTIFACTS_DIR / "classification_report.txt"
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report)
    mlflow.log_artifact(str(report_path), artifact_path="evaluation")

    # Log confusion matrix
    cm = confusion_matrix(y_test, y_pred).tolist()
    cm_path = ARTIFACTS_DIR / "confusion_matrix.json"
    cm_path.write_text(json.dumps({"confusion_matrix": cm}))
    mlflow.log_artifact(str(cm_path), artifact_path="evaluation")

    return metrics


def _evaluate_regressor(
    model: Any,
    X_test: np.ndarray,
    y_test: np.ndarray,
    run_id: str,
    logger: Any,
) -> dict[str, Any]:
    """Compute regression metrics and log to the active MLflow run."""
    y_pred = model.predict(X_test)

    mse  = float(mean_squared_error(y_test, y_pred))
    rmse = float(np.sqrt(mse))
    mae  = float(mean_absolute_error(y_test, y_pred))
    r2   = float(r2_score(y_test, y_pred))

    metrics: dict[str, float] = {
        "test_mse":  mse,
        "test_rmse": rmse,
        "test_mae":  mae,
        "test_r2":   r2,
    }

    mlflow.log_metrics(metrics)
    logger.info(f"Regression metrics: {metrics}")
    return metrics


@task(
    name="model-evaluation",
    description="Evaluate the trained model on the held-out test set.",
    retries=1,
    retry_delay_seconds=5,
    tags=["ml", "evaluation"],
)
def evaluate_model(
    training_metadata: dict[str, Any],
    preprocessing_metadata: dict[str, Any],
) -> dict[str, Any]:
    """
    Evaluate the model produced by train_model().

    Loads the model from *training_metadata["model_path"]*,
    loads test arrays from *preprocessing_metadata*, computes
    task-appropriate metrics, and logs them to the MLflow run.

    Returns
    -------
    dict with all computed metrics and a pass/fail flag.
    """
    logger = get_run_logger()

    model_path = training_metadata["model_path"]
    run_id     = training_metadata["run_id"]
    task_type  = training_metadata["task_type"]

    # ── Load model ────────────────────────────────────────────
    logger.info(f"Loading model from: {model_path}")
    with open(model_path, "rb") as f:
        model = pickle.load(f)

    # ── Load test arrays ──────────────────────────────────────
    X_test = np.load(preprocessing_metadata["X_test_path"])
    y_test = np.load(preprocessing_metadata["y_test_path"])
    logger.info(f"Evaluating on {X_test.shape[0]} test samples")

    # ── Resume MLflow run ─────────────────────────────────────
    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)

    with mlflow.start_run(run_id=run_id):
        if task_type == "classification":
            metrics = _evaluate_classifier(model, X_test, y_test, run_id, logger)
        else:
            metrics = _evaluate_regressor(model, X_test, y_test, run_id, logger)

        # Tag the run with evaluation status
        primary_metric = metrics.get("test_accuracy") or metrics.get("test_r2", 0.0)
        pass_threshold = 0.5  # adjust per use-case
        passed = primary_metric >= pass_threshold

        mlflow.set_tags({
            "evaluation_passed": str(passed),
            "primary_metric":    str(primary_metric),
        })

        if passed:
            # Transition model to Staging in registry
            client = mlflow.tracking.MlflowClient()
            registered_name = f"{training_metadata['dataset_name']}_{training_metadata['model_type']}"
            try:
                versions = client.search_model_versions(f"name='{registered_name}'")
                if versions:
                    latest_version = max(v.version for v in versions)
                    client.transition_model_version_stage(
                        name=registered_name,
                        version=latest_version,
                        stage="Staging",
                        archive_existing_versions=False,
                    )
                    logger.info(
                        f"Model '{registered_name}' v{latest_version} → Staging"
                    )
            except Exception as exc:
                logger.warning(f"Could not transition model stage: {exc}")

    logger.info(
        f"Evaluation complete. Primary metric: {primary_metric:.4f}. "
        f"Passed: {passed}"
    )

    return {
        "run_id":           run_id,
        "task_type":        task_type,
        "metrics":          metrics,
        "primary_metric":   primary_metric,
        "evaluation_passed": passed,
        "model_path":       model_path,
        "dataset_name":     training_metadata["dataset_name"],
    }
