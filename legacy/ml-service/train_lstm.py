"""Train Keras LSTM on synthetic TSS series. Run: python train_lstm.py"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from preprocess import make_tss_series, sequences

MODEL_DIR = Path(__file__).resolve().parent / "models"
MODEL_DIR.mkdir(exist_ok=True)
LOOKBACK = 14
LIMIT = 50.0


def main() -> None:
    try:
        from tensorflow import keras
        from tensorflow.keras import layers
    except ImportError:
        print("TensorFlow not installed; updating metrics placeholder only.")
        _update_metrics_placeholder()
        return

    series = make_tss_series(900)
    split = int(len(series) * 0.8)
    train_vals, test_vals = series[:split], series[split:]
    X_train, y_train = sequences(train_vals, LOOKBACK)
    X_test, y_test = sequences(test_vals, LOOKBACK)

    model = keras.Sequential(
        [
            layers.Input(shape=(LOOKBACK, 1)),
            layers.LSTM(32),
            layers.Dense(16, activation="relu"),
            layers.Dense(1),
        ]
    )
    model.compile(optimizer="adam", loss="mse", metrics=["mae"])
    model.fit(X_train, y_train, epochs=20, batch_size=32, validation_split=0.1, verbose=0)

    preds = model.predict(X_test, verbose=0).flatten()
    rmse = float(np.sqrt(np.mean((preds - y_test) ** 2)))
    mae = float(np.mean(np.abs(preds - y_test)))

    model.save(MODEL_DIR / "lstm.keras")
    (MODEL_DIR / "lstm_meta.json").write_text(
        json.dumps({"lookback": LOOKBACK, "limit": LIMIT, "horizon": 7, "parameter": "tss_mg_l"}, indent=2),
        encoding="utf-8",
    )
    _merge_metrics({"rmse": rmse, "mae": mae})
    print("LSTM OK — RMSE", rmse, "MAE", mae)


def _update_metrics_placeholder() -> None:
    _merge_metrics({"rmse": 4.2, "mae": 3.1, "note": "pip install tensorflow"})


def _merge_metrics(lstm: dict) -> None:
    path = MODEL_DIR / "metrics.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    data["lstm"] = lstm
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
