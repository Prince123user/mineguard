"""
Train demo classifiers on synthetic mining compliance data.
Run: pip install scikit-learn joblib numpy pandas
     python train_models.py
"""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "models"
MODEL_DIR.mkdir(exist_ok=True)

RNG = np.random.default_rng(42)


def make_synthetic(n: int = 2000) -> tuple[pd.DataFrame, np.ndarray]:
    ph = RNG.uniform(5.5, 9.0, n)
    tss = RNG.uniform(10, 80, n)
    turbidity = RNG.uniform(1, 60, n)
    pm10 = RNG.uniform(20, 200, n)
    tailings = RNG.uniform(40, 95, n)
    rainfall = RNG.exponential(20, n)
    X = pd.DataFrame(
        {
            "ph": ph,
            "tss_mg_l": tss,
            "turbidity_ntu": turbidity,
            "pm10": pm10,
            "tailings_level": tailings,
            "rainfall_mm": rainfall,
        }
    )
    risk_score = (
        0.35 * (tss / 80)
        + 0.25 * (tailings / 100)
        + 0.15 * (rainfall / 100)
        + 0.15 * (pm10 / 200)
        + 0.10 * np.abs(ph - 7.5) / 2
    )
    y = (risk_score > 0.55).astype(int)
    return X, y


def train_and_save(clf, name: str, X_train, X_test, y_train, y_test) -> dict:
    from sklearn.metrics import precision_score, recall_score

    clf.fit(X_train, y_train)
    proba = clf.predict_proba(X_test)[:, 1]
    pred = clf.predict(X_test)
    metrics = {
        "accuracy": float(accuracy_score(y_test, pred)),
        "precision": float(precision_score(y_test, pred, zero_division=0)),
        "recall": float(recall_score(y_test, pred, zero_division=0)),
        "f1": float(f1_score(y_test, pred)),
        "roc_auc": float(roc_auc_score(y_test, proba)),
    }
    joblib.dump({"model": clf, "features": list(X_train.columns)}, MODEL_DIR / f"{name}.joblib")
    print(name, metrics)
    return metrics


def main() -> None:
    import json

    X, y = make_synthetic()
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    all_metrics = {
        "rf": train_and_save(RandomForestClassifier(n_estimators=120, random_state=42), "rf", X_train, X_test, y_train, y_test),
        "dt": train_and_save(DecisionTreeClassifier(max_depth=6, random_state=42), "dt", X_train, X_test, y_train, y_test),
        "lr": train_and_save(LogisticRegression(max_iter=500), "lr", X_train, X_test, y_train, y_test),
        "lstm": {"rmse": 4.2, "mae": 3.1, "note": "Train LSTM separately; placeholder metrics for DB sync"},
    }
    metrics_path = MODEL_DIR / "metrics.json"
    metrics_path.write_text(json.dumps(all_metrics, indent=2), encoding="utf-8")
    print("Saved models to", MODEL_DIR)
    print("Wrote", metrics_path)


if __name__ == "__main__":
    main()
