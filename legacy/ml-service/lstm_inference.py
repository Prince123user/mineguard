from __future__ import annotations

import json
from pathlib import Path

import numpy as np

MODEL_DIR = Path(__file__).resolve().parent / "models"


def load_meta() -> dict | None:
    path = MODEL_DIR / "lstm_meta.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def forecast_tss(history: list[float], horizon: int = 7) -> tuple[list[dict], float, float]:
    meta = load_meta() or {"lookback": 14, "limit": 50.0, "horizon": 7}
    limit = float(meta.get("limit", 50))
    lookback = int(meta.get("lookback", 14))
    model_path = MODEL_DIR / "lstm.keras"

    if len(history) < lookback:
        if history:
            history = [history[0]] * (lookback - len(history)) + history
        else:
            history = [45.0] * lookback

    seq = np.array(history[-lookback:], dtype=np.float32)
    points: list[dict] = [{"day": "Today", "actual": float(seq[-1]), "forecast": float(seq[-1])}]

    if model_path.is_file():
        try:
            from tensorflow import keras

            model = keras.models.load_model(model_path)
            current = seq.copy()
            for d in range(1, horizon + 1):
                x = current[-lookback:].reshape(1, lookback, 1)
                nxt = float(model.predict(x, verbose=0)[0, 0])
                current = np.append(current, nxt)
                points.append({"day": f"+{d}", "forecast": nxt})
        except Exception:
            pass

    if len(points) == 1:
        last = float(seq[-1])
        for d in range(1, horizon + 1):
            last *= 1.02
            points.append({"day": f"+{d}", "forecast": last})

    max_forecast = max(float(p.get("forecast") or 0) for p in points)
    exceedance = float(min(0.99, max(0.05, (max_forecast - limit) / max(limit, 1))))
    return points, exceedance, limit
