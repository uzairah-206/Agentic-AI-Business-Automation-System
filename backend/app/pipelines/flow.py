"""
backend/app/pipelines/flow.py

Prefect flow: Full ML training pipeline.
Wires ingest → preprocess → train → evaluate into a single deployable flow.
"""

from __future__ import annotations

from typing import Any

from prefect import flow, get_run_logger
from prefect.task_runners import SequentialTaskRunner

from backend.app.pipelines.evaluate import evaluate_model
from backend.app.pipelines.ingest import ingest_data
from backend.app.pipelines.preprocess import preprocess_data
from backend.app.pipelines.train import train_model


@flow(
    name="ml-training-pipeline",
    description="End-to-end ML training: ingest → preprocess → train → evaluate.",
    task_runner=SequentialTaskRunner(),
    retries=0,
    version="1.0.0",
)
def ml_training_pipeline(
    source_path: str,
    target_column: str,
    dataset_name: str = "dataset",
    model_type: str = "gradient_boosting",
    test_size: float = 0.2,
    experiment_name: str | None = None,
    extra_model_params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Full ML training pipeline.

    Parameters
    ----------
    source_path:
        Path to the raw CSV/Excel dataset.
    target_column:
        Name of the column to predict.
    dataset_name:
        Logical name for this dataset (used in file and MLflow naming).
    model_type:
        Model key (e.g. 'gradient_boosting', 'logistic_regression').
    test_size:
        Fraction of data to reserve as the test split.
    experiment_name:
        MLflow experiment name (defaults to settings value).
    extra_model_params:
        Optional dict of hyperparameter overrides for the sklearn model.

    Returns
    -------
    Full evaluation metadata dict.
    """
    logger = get_run_logger()
    logger.info(
        f"Starting ML pipeline | dataset={dataset_name} | "
        f"target={target_column} | model={model_type}"
    )

    # ── Stage 1: Ingest ───────────────────────────────────────
    ingestion_meta = ingest_data(
        source_path=source_path,
        dataset_name=dataset_name,
    )

    # ── Stage 2: Preprocess ───────────────────────────────────
    preprocessing_meta = preprocess_data(
        ingestion_metadata=ingestion_meta,
        target_column=target_column,
        test_size=test_size,
    )

    # ── Stage 3: Train ────────────────────────────────────────
    training_meta = train_model(
        preprocessing_metadata=preprocessing_meta,
        model_type=model_type,
        experiment_name=experiment_name,
        extra_params=extra_model_params,
    )

    # ── Stage 4: Evaluate ─────────────────────────────────────
    evaluation_meta = evaluate_model(
        training_metadata=training_meta,
        preprocessing_metadata=preprocessing_meta,
    )

    logger.info(
        f"Pipeline complete | "
        f"passed={evaluation_meta['evaluation_passed']} | "
        f"metric={evaluation_meta['primary_metric']:.4f}"
    )

    return evaluation_meta


# ── Convenience entry-point for local runs ────────────────────
if __name__ == "__main__":
    result = ml_training_pipeline(
        source_path="./data/sample/iris.csv",
        target_column="species",
        dataset_name="iris",
        model_type="gradient_boosting",
    )
    print(result)
