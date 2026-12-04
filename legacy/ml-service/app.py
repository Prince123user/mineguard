"""MineGuard ML service — sklearn + LSTM."""
from __future__ import annotations

import json
from pathlib import Path

from flask import Flask, jsonify, request

from lstm_inference import forecast_tss

app = Flask(__name__)

ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "models"
W1, W2 = 0.5, 0.5
FEATURES = ["ph", "tss_mg_l", "turbidity_ntu", "pm10", "tailings_level", "rainfall_mm"]


def load_model(name: str):
    path = MODEL_DIR / f"{name}.joblib"
    if not path.is_file():
        return None
    try:
        import joblib

        return joblib.load(path)
    except Exception:
        return None


def fuse(classifier_prob: float, lstm_prob: float) -> float:
    return round(W1 * classifier_prob + W2 * lstm_prob, 2)


def risk_level(score: float) -> str:
    if score > 0.70:
        return "High"
    if score >= 0.40:
        return "Medium"
    return "Low"


def predict_classifier_prob(data: dict) -> tuple[float, list[dict], str]:
    bundle = load_model("rf")
    if not bundle:
        return 0.79, _static_factors(), "mock"
    model = bundle["model"]
    cols = bundle.get("features", FEATURES)
    row = [[float(data.get(c, 0)) for c in cols]]
    prob = float(model.predict_proba(row)[0][1])
    factors = []
    if hasattr(model, "feature_importances_"):
        imps = model.feature_importances_
        pairs = sorted(zip(cols, imps), key=lambda x: x[1], reverse=True)
        for name, val in pairs[:5]:
            factors.append({"name": name, "value": round(float(val), 2)})
    return prob, factors or _static_factors(), "random_forest"


def lstm_from_data(data: dict) -> tuple[float, list[dict]]:
    history = data.get("tss_history")
    if not isinstance(history, list):
        tss = float(data.get("tss_mg_l", 45))
        history = [tss * 0.92, tss * 0.95, tss * 0.97, tss]
    points, exceedance, _ = forecast_tss([float(x) for x in history])
    return exceedance, points


def _static_factors() -> list[dict]:
    return [
        {"name": "TSS trend", "value": 0.31},
        {"name": "Rainfall", "value": 0.22},
        {"name": "Tailings level", "value": 0.17},
    ]


@app.get("/health")
def health():
    return jsonify(
        {
            "ok": True,
            "rf_loaded": load_model("rf") is not None,
            "lstm_loaded": (MODEL_DIR / "lstm.keras").is_file(),
        }
    )


@app.post("/predict/risk")
def predict_risk():
    data = request.get_json(silent=True) or {}
    clf_prob, factors, model_name = predict_classifier_prob(data)
    lstm_prob, forecast_points = lstm_from_data(data)
    final = fuse(clf_prob, lstm_prob)
    return jsonify(
        {
            "site_id": data.get("site_id"),
            "risk_level": risk_level(final),
            "final_score": final,
            "classifier_probability": clf_prob,
            "lstm_exceedance_probability": lstm_prob,
            "model": model_name,
            "top_factors": factors,
            "forecast_series": forecast_points,
            "source": "ml_service" if model_name != "mock" else "mock_fallback",
        }
    )


@app.get("/forecast/<site_id>")
def forecast(site_id: str):
    tss = float(request.args.get("tss", 45))
    hist = [float(x) for x in request.args.getlist("history")] or [tss * 0.9, tss * 0.95, tss]
    points, exceedance, limit = forecast_tss(hist)
    return jsonify(
        {
            "site_id": site_id,
            "parameter": "TSS",
            "horizon_days": 7,
            "exceedance_probability": exceedance,
            "regulatory_limit": limit,
            "series": points,
        }
    )


@app.get("/models/compare")
def models_compare():
    metrics_path = MODEL_DIR / "metrics.json"
    metrics = json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.is_file() else {}
    out = []
    for key, label in [("rf", "Random Forest"), ("dt", "Decision Tree"), ("lr", "Logistic Regression")]:
        row = {"name": label, "loaded": load_model(key) is not None}
        if key in metrics:
            row.update(metrics[key])
        out.append(row)
    return jsonify({"classifiers": out, "lstm": metrics.get("lstm", {"rmse": 4.2, "mae": 3.1})})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
