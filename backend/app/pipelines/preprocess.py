"""
backend/app/pipelines/preprocess.py

Prefect task: Data preprocessing.
Cleans data, handles missing values, encodes categoricals,
and scales numeric features. Saves the processed artifact.
"""

from __future__ import annotations

import pickle
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from prefect import get_run_logger, task
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, StandardScaler

PROCESSED_DATA_DIR = Path("./data/processed")
ARTIFACTS_DIR = Path("./data/artifacts")


@task(
    name="data-preprocessing",
    description="Clean, encode, and scale the ingested dataset.",
    retries=1,
    retry_delay_seconds=5,
    tags=["data", "preprocessing"],
)
def preprocess_data(
    ingestion_metadata: dict[str, Any],
    target_column: str,
    test_size: float = 0.2,
    random_state: int = 42,
) -> dict[str, Any]:
    """
    Preprocess the ingested dataset.

    Steps:
    1. Load raw data from ingestion_metadata["raw_path"]
    2. Drop rows where target is null
    3. Separate features (X) and target (y)
    4. Build a ColumnTransformer: StandardScaler + OneHotEncoder
    5. Split into train/test sets
    6. Fit transformer on train, transform both splits
    7. Persist preprocessed arrays + transformer to disk

    Returns:
        {
            "X_train_path": str,
            "X_test_path": str,
            "y_train_path": str,
            "y_test_path": str,
            "transformer_path": str,
            "label_encoder_path": str | None,
            "feature_names": list[str],
            "train_rows": int,
            "test_rows": int,
            "target_column": str,
            "task_type": "classification" | "regression",
        }
    """
    from sklearn.model_selection import train_test_split

    logger = get_run_logger()
    raw_path = ingestion_metadata["raw_path"]
    suffix = ingestion_metadata.get("suffix", ".csv")

    logger.info(f"Loading raw data from: {raw_path}")
    df = pd.read_csv(raw_path) if suffix == ".csv" else pd.read_excel(raw_path)

    # ── Drop rows with missing target ─────────────────────────
    before = len(df)
    df = df.dropna(subset=[target_column])
    dropped = before - len(df)
    if dropped:
        logger.warning(f"Dropped {dropped} rows with null target '{target_column}'")

    # ── Separate X / y ────────────────────────────────────────
    y_raw = df[target_column]
    X = df.drop(columns=[target_column])

    # ── Detect task type ──────────────────────────────────────
    is_classification = (
        y_raw.dtype == "object"
        or y_raw.nunique() <= 20
        and y_raw.dtype in ("int64", "int32")
    )
    task_type = "classification" if is_classification else "regression"
    logger.info(f"Detected task type: {task_type}")

    # ── Encode target ─────────────────────────────────────────
    label_encoder_path: str | None = None
    if is_classification and y_raw.dtype == "object":
        le = LabelEncoder()
        y = le.fit_transform(y_raw)
        ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
        label_encoder_path = str(ARTIFACTS_DIR / "label_encoder.pkl")
        with open(label_encoder_path, "wb") as f:
            pickle.dump(le, f)
        logger.info(f"Label encoder saved: {label_encoder_path}")
    else:
        y = y_raw.values

    # ── Identify column types ─────────────────────────────────
    numeric_cols = X.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols = X.select_dtypes(include=["object", "category"]).columns.tolist()

    logger.info(
        f"Numeric features: {len(numeric_cols)}, "
        f"Categorical features: {len(categorical_cols)}"
    )

    # ── Build ColumnTransformer ───────────────────────────────
    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])

    transformers = []
    if numeric_cols:
        transformers.append(("numeric", numeric_pipeline, numeric_cols))
    if categorical_cols:
        transformers.append(("categorical", categorical_pipeline, categorical_cols))

    if not transformers:
        raise ValueError("No numeric or categorical features found after splitting.")

    transformer = ColumnTransformer(transformers=transformers, remainder="drop")

    # ── Train/test split ──────────────────────────────────────
    X_train_raw, X_test_raw, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state,
        stratify=y if is_classification else None,
    )

    # ── Fit transformer on train, transform both ──────────────
    X_train = transformer.fit_transform(X_train_raw)
    X_test = transformer.transform(X_test_raw)

    # ── Derive feature names after encoding ───────────────────
    try:
        feature_names = transformer.get_feature_names_out().tolist()
    except Exception:
        feature_names = [f"feature_{i}" for i in range(X_train.shape[1])]

    # ── Persist artifacts ─────────────────────────────────────
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    dataset_name = ingestion_metadata.get("dataset_name", "dataset")
    paths = {
        "X_train_path": str(PROCESSED_DATA_DIR / f"{dataset_name}_X_train.npy"),
        "X_test_path":  str(PROCESSED_DATA_DIR / f"{dataset_name}_X_test.npy"),
        "y_train_path": str(PROCESSED_DATA_DIR / f"{dataset_name}_y_train.npy"),
        "y_test_path":  str(PROCESSED_DATA_DIR / f"{dataset_name}_y_test.npy"),
        "transformer_path": str(ARTIFACTS_DIR / f"{dataset_name}_transformer.pkl"),
    }

    np.save(paths["X_train_path"], X_train)
    np.save(paths["X_test_path"],  X_test)
    np.save(paths["y_train_path"], y_train)
    np.save(paths["y_test_path"],  y_test)

    with open(paths["transformer_path"], "wb") as f:
        pickle.dump(transformer, f)

    logger.info(
        f"Preprocessing complete. "
        f"Train: {X_train.shape}, Test: {X_test.shape}"
    )

    return {
        **paths,
        "label_encoder_path": label_encoder_path,
        "feature_names": feature_names,
        "train_rows": int(X_train.shape[0]),
        "test_rows": int(X_test.shape[0]),
        "n_features": int(X_train.shape[1]),
        "target_column": target_column,
        "task_type": task_type,
        "dataset_name": dataset_name,
    }
