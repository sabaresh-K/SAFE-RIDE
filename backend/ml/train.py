"""Train the SafeRide GradientBoostingClassifier risk prediction model.

Run from saferide/ directory:
    python backend/ml/train.py
"""

from __future__ import annotations

from pathlib import Path
import sys
import joblib
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

# Ensure direct execution (`python backend/ml/train.py`) resolves package imports
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.ml.generate_data import DATA_PATH, load_or_generate_data

MODEL_PATH = PROJECT_ROOT / "models" / "risk_model.joblib"

NUMERIC_FEATURES = ["latitude", "longitude", "hour", "day_of_week", "near_junction"]
CATEGORICAL_FEATURES = ["road_type", "lighting", "weather", "user_type"]
FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def train_and_save_model(model_path: Path | None = None) -> dict:
    """Load or generate data, train GradientBoostingClassifier, evaluate, and save artifact."""
    df, generated = load_or_generate_data(DATA_PATH)
    source_note = "newly generated synthetic" if generated else "existing CSV"
    print(f"[SafeRide ML] Using {source_note} dataset: {DATA_PATH} ({len(df)} rows)")
    print("[SafeRide ML] Class distribution:")
    print(df["severity"].value_counts().to_string())

    X = df[FEATURE_COLUMNS]
    y = df["severity"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", "passthrough", NUMERIC_FEATURES),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                CATEGORICAL_FEATURES,
            ),
        ]
    )

    clf = GradientBoostingClassifier(
        n_estimators=220,
        learning_rate=0.08,
        max_depth=4,
        subsample=0.9,
        random_state=42,
    )

    pipeline = Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", clf),
    ])

    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)

    accuracy = float(accuracy_score(y_test, y_pred))
    report = classification_report(y_test, y_pred, digits=4)

    print(f"\n[SafeRide ML] Test Accuracy: {accuracy:.4f}")
    print("[SafeRide ML] Classification Report:")
    print(report)

    cat_encoder: OneHotEncoder = pipeline.named_steps["preprocessor"].named_transformers_["cat"]
    encoded_cat_names = list(cat_encoder.get_feature_names_out(CATEGORICAL_FEATURES))
    all_feature_names = NUMERIC_FEATURES + encoded_cat_names
    importances = pipeline.named_steps["classifier"].feature_importances_

    artifact = {
        "pipeline": pipeline,
        "classes": list(pipeline.named_steps["classifier"].classes_),
        "feature_names": all_feature_names,
        "feature_importances": np.asarray(importances, dtype=float),
        "accuracy": accuracy,
        "dataset_rows": int(len(df)),
        "is_synthetic": True,
    }

    target_model_path = model_path or MODEL_PATH
    target_model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, target_model_path)
    print(f"[SafeRide ML] Saved model artifact to {target_model_path}")
    return artifact


if __name__ == "__main__":
    train_and_save_model()
