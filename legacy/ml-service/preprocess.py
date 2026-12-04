"""Shared preprocessing for classifiers and LSTM."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler


FEATURE_COLS = ["ph", "tss_mg_l", "turbidity_ntu", "pm10", "tailings_level", "rainfall_mm"]


def clean_frame(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in FEATURE_COLS:
        if col not in out.columns:
            out[col] = np.nan
    out = out[FEATURE_COLS]
    out = out.apply(pd.to_numeric, errors="coerce")
    out = out.fillna(out.median(numeric_only=True))
    return out


def scale_train_test(
    X_train: pd.DataFrame, X_test: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, StandardScaler]:
    scaler = StandardScaler()
    X_tr = pd.DataFrame(scaler.fit_transform(X_train), columns=X_train.columns)
    X_te = pd.DataFrame(scaler.transform(X_test), columns=X_test.columns)
    return X_tr, X_te, scaler


def make_tss_series(n: int = 800, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    base = 40 + np.cumsum(rng.normal(0, 1.2, n))
    seasonal = 3 * np.sin(np.linspace(0, 12 * np.pi, n))
    return np.clip(base + seasonal, 15, 85).astype(np.float32)


def sequences(values: np.ndarray, lookback: int = 14) -> tuple[np.ndarray, np.ndarray]:
    X, y = [], []
    for i in range(lookback, len(values)):
        X.append(values[i - lookback : i])
        y.append(values[i])
    return np.array(X)[..., np.newaxis], np.array(y)
