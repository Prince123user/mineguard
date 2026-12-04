"""Live prediction with the active model run."""
import json
import logging

import joblib
import numpy as np
import pandas as pd
from django.db import transaction

from monitoring.models import RISK_FROM_INT, Parameter, Station

from . import features as F
from .models import CLASSIFIERS, ModelRun, Prediction
from .training import lstm_inputs

log = logging.getLogger("amp")


def _period_end(period):
    return period.end_time.date()


def predict_current(run=None):
    """Predict t + h for each station and regulated parameter.

    Returns the new Prediction rows (empty if no model has been trained).
    """
    run = run or ModelRun.active()
    if run is None:
        return []
    d = run.artifact_dir
    cols = json.loads((d / "features.json").read_text(encoding="utf-8"))
    models = {k: joblib.load(d / f"{k}.joblib") for k in CLASSIFIERS}
    frame = F.build_frame(run.period, run.horizon)
    if frame.rows.empty:
        return []
    rows = frame.rows
    latest = rows[rows["margin_0"].notna()].sort_values("period").groupby(["station_id", "parameter_id"]).tail(1)
    if latest.empty:
        return []
    X = latest.reindex(columns=cols)  # context inputs added after training become NaN and are imputed
    probs = {k: m.predict_proba(X) for k, m in models.items()}

    forecasts = np.full(len(latest), np.nan)
    if run.lstm_available and (d / "lstm.keras").exists():
        try:
            from tensorflow import keras

            model = keras.models.load_model(d / "lstm.keras")
            stats = json.loads((d / "lstm_stats.json").read_text(encoding="utf-8"))
            keys = list(zip(latest["station_id"], latest["parameter_id"], latest["period"]))
            z = model.predict(lstm_inputs(rows, keys, stats, run.lookback), verbose=0).ravel()
            musd = np.array([stats.get(f"{s}:{p}", [np.nan, np.nan]) for s, p, _ in keys])
            forecasts = z * musd[:, 1] + musd[:, 0]  # unseen series get NaN, shown as "no forecast"
        except Exception:
            log.exception("LSTM forecast failed; continuing with classifiers only")

    stations = Station.objects.in_bulk(latest["station_id"].unique().tolist())
    params = Parameter.objects.in_bulk(latest["parameter_id"].unique().tolist())
    created = []
    with transaction.atomic():
        Prediction.objects.filter(is_current=True).update(is_current=False)
        for i, (_, r) in enumerate(latest.iterrows()):
            levels = {}
            for k, m in models.items():
                full = np.zeros(3)
                full[m.classes_.astype(int)] = probs[k][i]
                levels[k] = full
            fc = forecasts[i]
            created.append(
                Prediction.objects.create(
                    run=run,
                    station=stations[int(r["station_id"])],
                    parameter=params[int(r["parameter_id"])],
                    base_period=_period_end(r["period"]),
                    target_period=_period_end(r["target_period"]),
                    last_value=float(r["value"]),
                    rf_level=RISK_FROM_INT[int(np.argmax(levels["rf"]))],
                    dt_level=RISK_FROM_INT[int(np.argmax(levels["dt"]))],
                    lr_level=RISK_FROM_INT[int(np.argmax(levels["lr"]))],
                    probabilities={k: [round(float(x), 4) for x in v] for k, v in levels.items()},
                    forecast_value=None if np.isnan(fc) else float(fc),
                    persistence_value=float(r["value"]),
                    seasonal_value=None if pd.isna(r["seasonal_value"]) else float(r["seasonal_value"]),
                )
            )
    return created


def current_predictions(station=None, parameter=None):
    qs = Prediction.objects.filter(is_current=True).select_related("run", "station", "parameter")
    if station:
        qs = qs.filter(station=station)
    if parameter:
        qs = qs.filter(parameter=parameter)
    return qs


def chart_series(station, parameter, n_periods=24):
    """Period means for the forecast chart, plus the current forecast."""
    run = ModelRun.active()
    period = run.period if run else "M"
    frame = F.build_frame(period, run.horizon if run else 1)
    if frame.rows.empty:
        return None
    s = frame.rows[(frame.rows["station_id"] == station.pk) & (frame.rows["parameter_id"] == parameter.pk)]
    s = s.sort_values("period").tail(n_periods)
    if s.empty:
        return None
    pred = current_predictions(station, parameter).first()
    target_label = str(pd.Period(pred.target_period, freq=F.PANDAS_FREQ[period])) if pred else None
    return {
        "target_label": target_label,
        "labels": [str(p) for p in s["period"]],
        "values": [None if pd.isna(v) else round(float(v), 4) for v in s["value"]],
        "period": period,
        "prediction": pred,
    }
