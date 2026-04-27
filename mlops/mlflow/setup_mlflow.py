"""
mlops/mlflow/setup_mlflow.py

One-time MLflow setup script:
  1. Creates the main experiment
  2. Trains a demo model on the Iris dataset
  3. Registers the model in the MLflow Model Registry
  4. Transitions it to Staging

Run with: python mlops/mlflow/setup_mlflow.py
Requires MLFLOW_TRACKING_URI to be set (or uses localhost:5000).
"""

from __future__ import annotations

import os
import pickle
from pathlib import Path

import mlflow
import mlflow.sklearn
import numpy as np
from sklearn.datasets import load_iris
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler


def setup_demo_model() -> None:
    tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
    mlflow.set_tracking_uri(tracking_uri)

    exp_name = os.getenv("MLFLOW_EXPERIMENT_NAME", "agentic-ai-experiments")
    exp = mlflow.get_experiment_by_name(exp_name)
    if exp is None:
        exp_id = mlflow.create_experiment(exp_name)
        print(f"Created experiment: {exp_name} (id={exp_id})")
    else:
        print(f"Experiment already exists: {exp_name}")

    # ── Train on Iris ─────────────────────────────────────────
    iris = load_iris()
    X, y = iris.data, iris.target
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s  = scaler.transform(X_test)

    model = GradientBoostingClassifier(n_estimators=50, random_state=42)
    model.fit(X_train_s, y_train)
    acc = accuracy_score(y_test, model.predict(X_test_s))

    print(f"Demo model accuracy: {acc:.4f}")

    with mlflow.start_run(run_name="iris_demo_setup") as run:
        mlflow.log_params({
            "model_type":   "gradient_boosting",
            "n_estimators": 50,
            "dataset":      "iris",
        })
        mlflow.log_metric("test_accuracy", acc)

        mlflow.sklearn.log_model(
            sk_model=model,
            artifact_path="model",
            registered_model_name="iris_gradient_boosting",
            input_example=X_train_s[:5],
        )
        run_id = run.info.run_id

    # ── Save demo pickle locally ──────────────────────────────
    models_dir = Path("./models")
    models_dir.mkdir(exist_ok=True)
    with open(models_dir / "iris_gradient_boosting.pkl", "wb") as f:
        pickle.dump(model, f)
    print("Local pickle saved: ./models/iris_gradient_boosting.pkl")

    # ── Transition to Staging ─────────────────────────────────
    try:
        client = mlflow.tracking.MlflowClient()
        versions = client.search_model_versions("name='iris_gradient_boosting'")
        if versions:
            latest = max(v.version for v in versions)
            client.transition_model_version_stage(
                name="iris_gradient_boosting",
                version=latest,
                stage="Staging",
            )
            print(f"Model 'iris_gradient_boosting' v{latest} → Staging")
    except Exception as exc:
        print(f"Warning: Could not transition model: {exc}")

    print(f"\nSetup complete! MLflow Run ID: {run_id}")
    print(f"View at: {tracking_uri}/#/experiments")


if __name__ == "__main__":
    setup_demo_model()
