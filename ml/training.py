"""Train and evaluate both prediction pipelines.

Classifiers (RF, DT, multinomial LR) predict the risk level at t + h.
The LSTM forecasts the numeric value at t + h. Each is judged on its own
metrics against simple baselines, on a test period that is later in time
than anything the models were fitted or tuned on.
"""
import json
import logging
import random

import joblib
import numpy as np
import pandas as pd
from django.conf import settings
from django.utils import timezone
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import ParameterGrid
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from monitoring.models import Parameter, Reading

from . import features as F
from .models import CLASSIFIERS, ModelRun

log = logging.getLogger("amp")
SEED = 42
CLASSES = [0, 1, 2]

CANDIDATES = {
    "rf": (
        RandomForestClassifier(n_estimators=300, class_weight="balanced", random_state=SEED, n_jobs=-1),
        {"max_depth": [None, 6, 10], "min_samples_leaf": [1, 3]},
    ),
    "dt": (
        DecisionTreeClassifier(class_weight="balanced", random_state=SEED),
        {"max_depth": [3, 5, 8, None], "min_samples_leaf": [1, 5]},
    ),
    "lr": (
        # lbfgs fits a multinomial (softmax) model for three classes.
        LogisticRegression(class_weight="balanced", max_iter=2000, random_state=SEED),
        {"C": [0.1, 1.0, 10.0]},
    ),
}


def make_pipeline(estimator):
    # Imputer and scaler live inside the pipeline, so they are fitted on
    # training rows only and merely applied to validation and test rows.
    return Pipeline(
        [("impute", SimpleImputer(strategy="median", keep_empty_features=True)), ("scale", StandardScaler()), ("clf", estimator)]
    )


def classification_metrics(y_true, y_pred):
    return {
        "macro_f1": float(f1_score(y_true, y_pred, labels=CLASSES, average="macro", zero_division=0)),
        "high_recall": float(recall_score(y_true, y_pred, labels=[2], average="macro", zero_division=0)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_precision": float(precision_score(y_true, y_pred, labels=CLASSES, average="macro", zero_division=0)),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=CLASSES).tolist(),
        "n": int(len(y_true)),
    }


def regression_metrics(y_true, y_pred):
    err = np.asarray(y_pred, float) - np.asarray(y_true, float)
    return {"mae": float(np.mean(np.abs(err))), "rmse": float(np.sqrt(np.mean(err**2))), "n": int(len(err))}


# ---------------------------------------------------------------------------
def train_classifiers(tr, va, te, cols, out_dir):
    X_tr, y_tr = tr[cols], tr["target_level"].astype(int)
    X_va, y_va = va[cols], va["target_level"].astype(int)
    X_te, y_te = te[cols], te["target_level"].astype(int)
    X_trva, y_trva = pd.concat([X_tr, X_va]), pd.concat([y_tr, y_va])
    results, fitted = {}, {}
    for key, (estimator, grid) in CANDIDATES.items():
        best = None
        for params in ParameterGrid(grid):
            pipe = make_pipeline(clone(estimator).set_params(**params))
            pipe.fit(X_tr, y_tr)
            score = f1_score(y_va, pipe.predict(X_va), labels=CLASSES, average="macro", zero_division=0)
            if best is None or score > best[0]:
                best = (score, params)
        # Refit on training + validation with the chosen settings; test stays unseen.
        pipe = make_pipeline(clone(estimator).set_params(**best[1]))
        pipe.fit(X_trva, y_trva)
        pred = pipe.predict(X_te)
        imp = permutation_importance(
            pipe, X_te, y_te, scoring="f1_macro", n_repeats=10, random_state=SEED, n_jobs=1
        )
        order = np.argsort(-imp.importances_mean)
        results[key] = {
            "name": CLASSIFIERS[key],
            "params": {k: v for k, v in best[1].items()},
            "validation_macro_f1": float(best[0]),
            "test": classification_metrics(y_te, pred),
            "importance": [
                {"feature": cols[i], "label": F.describe_feature(cols[i]),
                 "mean": float(imp.importances_mean[i]), "std": float(imp.importances_std[i])}
                for i in order[:10]
            ],
        }  # fmt: skip
        fitted[key] = pipe
        joblib.dump(pipe, out_dir / f"{key}.joblib")

    # Baselines.
    dummy = DummyClassifier(strategy="most_frequent").fit(X_trva, y_trva)
    results["baseline_majority"] = {
        "name": f"Majority class ({F.LABELS[int(dummy.classes_[np.argmax(dummy.class_prior_)])]})",
        "test": classification_metrics(y_te, dummy.predict(X_te)),
    }
    same = te["level_0"].fillna(0).astype(int)
    results["baseline_same_level"] = {
        "name": "Same level as period t",
        "test": classification_metrics(y_te, same),
    }
    return results, fitted


# ---------------------------------------------------------------------------
def _series_stats(rows, train_end):
    """Per-series mean/std from training periods only."""
    stats = {}
    tr = rows[rows["period"] <= train_end]
    for (sid, pid), g in tr.groupby(["station_id", "parameter_id"]):
        v = g["value"].dropna()
        mu = float(v.mean()) if len(v) else 0.0
        sd = float(v.std()) if len(v) > 1 else 0.0
        stats[f"{sid}:{pid}"] = [mu, sd if sd > 1e-9 else (abs(mu) * 0.1 or 1.0)]
    return stats


def lstm_inputs(all_rows, keys, stats, lookback):
    """Window of the last `lookback` periods for each requested row.

    Channels: standardised value (forward-filled), observed mask,
    month sin/cos, and the medium one-hot.
    """
    X = []
    by_series = {k: g.sort_values("period").reset_index(drop=True) for k, g in all_rows.groupby(["station_id", "parameter_id"])}
    for sid, pid, period in keys:
        g = by_series[(sid, pid)]
        mu, sd = stats.get(f"{sid}:{pid}", [0.0, 1.0])
        end = int(g.index[g["period"] == period][0])
        w = g.iloc[max(0, end - lookback + 1): end + 1]
        z = ((w["value"] - mu) / sd).ffill().fillna(0.0).to_numpy()
        mask = w["value"].notna().astype(float).to_numpy()
        months = w["period"].dt.month.to_numpy()
        med = [w[f"is_{m}"].iloc[0] for m in F.MEDIA]
        steps = np.column_stack(
            [z, mask, np.sin(2 * np.pi * months / 12), np.cos(2 * np.pi * months / 12)] + [np.full(len(w), m) for m in med]
        )
        if len(steps) < lookback:  # pad the start of short histories
            steps = np.vstack([np.zeros((lookback - len(steps), steps.shape[1])), steps])
        X.append(steps)
    return np.asarray(X, dtype="float32")


def train_lstm(frame, tr, va, te, train_end, lookback, out_dir):
    try:
        import tensorflow as tf
        from tensorflow import keras
    except ImportError:
        return {"available": False, "reason": "TensorFlow is not installed."}, None

    tf.keras.utils.set_random_seed(SEED)
    rows = frame.rows
    stats = _series_stats(rows, train_end)

    def xy(part):
        part = part[part["target_value"].notna()]
        keys = list(zip(part["station_id"], part["parameter_id"], part["period"]))
        X = lstm_inputs(rows, keys, stats, lookback)
        musd = np.array([stats.get(f"{s}:{p}", [0.0, 1.0]) for s, p, _ in keys])
        y = (part["target_value"].to_numpy() - musd[:, 0]) / musd[:, 1]
        return X, y.astype("float32"), part, musd

    X_tr, y_tr, _, _ = xy(tr)
    X_va, y_va, _, _ = xy(va)
    X_te, y_te, te_rows, te_musd = xy(te)
    model = keras.Sequential(
        [
            keras.layers.Input(shape=(lookback, X_tr.shape[2])),
            keras.layers.LSTM(32),
            keras.layers.Dropout(0.2),
            keras.layers.Dense(16, activation="relu"),
            keras.layers.Dense(1),
        ]
    )
    model.compile(optimizer=keras.optimizers.Adam(1e-3), loss="mse")
    hist = model.fit(
        X_tr, y_tr, validation_data=(X_va, y_va), epochs=300, batch_size=32, verbose=0,
        callbacks=[keras.callbacks.EarlyStopping(patience=20, restore_best_weights=True)],
    )  # fmt: skip
    model.save(out_dir / "lstm.keras")
    (out_dir / "lstm_stats.json").write_text(json.dumps(stats), encoding="utf-8")

    pred = model.predict(X_te, verbose=0).ravel() * te_musd[:, 1] + te_musd[:, 0]
    te_rows = te_rows.assign(lstm=pred)
    per_param = {}
    params = {p.pk: p for p in Parameter.objects.all()}
    for pid, g in te_rows.groupby("parameter_id"):
        p = params[pid]
        seasonal = g[g["seasonal_value"].notna()]
        per_param[p.key] = {
            "name": p.name,
            "unit": p.unit,
            "lstm": regression_metrics(g["target_value"], g["lstm"]),
            "persistence": regression_metrics(g["target_value"], g["value"]),
            "seasonal_naive": (
                regression_metrics(seasonal["target_value"], seasonal["seasonal_value"]) if len(seasonal) else None
            ),
        }
    return {
        "available": True,
        "epochs_run": len(hist.history["loss"]),
        "best_val_loss": float(min(hist.history["val_loss"])),
        "per_parameter": per_param,
    }, te_rows


def alert_scores(te, classifier, lstm_rows):
    """False Alarm Rate and Missed Exceedance Rate in the test period.

    An early warning is raised when the classifier predicts high, or the
    LSTM forecast is outside the limit.
      FAR = warnings not followed by an exceedance / all warnings
      MER = exceedances with no warning beforehand / all exceedances
    """
    te = te.copy()
    te["clf_high"] = classifier.predict(te[classifier.feature_names_in_]) == 2
    te["fc_high"] = False
    if lstm_rows is not None:
        params = {p.pk: p for p in Parameter.objects.all()}
        fc = lstm_rows.set_index(["station_id", "parameter_id", "period"])["lstm"]
        idx = pd.MultiIndex.from_frame(te[["station_id", "parameter_id", "period"]])
        vals = fc.reindex(idx).to_numpy()
        te["fc_high"] = [
            params[pid].risk_level(v) == "high" if not np.isnan(v) else False
            for pid, v in zip(te["parameter_id"], vals)
        ]

    def score(warn):
        actual = te["target_level"] == 2
        n_warn, n_exc = int(warn.sum()), int(actual.sum())
        return {
            "warnings": n_warn,
            "exceedances": n_exc,
            "false_alarm_rate": float((warn & ~actual).sum() / n_warn) if n_warn else None,
            "missed_exceedance_rate": float((actual & ~warn).sum() / n_exc) if n_exc else None,
        }

    return {
        "classifier_only": score(te["clf_high"]),
        "classifier_or_forecast": score(te["clf_high"] | te["fc_high"]),
    }


# ---------------------------------------------------------------------------
def run_training(user=None):
    """Train everything, save a ModelRun, and return it."""
    cfg = settings.AMP
    random.seed(SEED)
    np.random.seed(SEED)
    run = ModelRun.objects.create(
        started_by=user, period=cfg["PERIOD"], horizon=cfg["HORIZON"], lookback=cfg["LOOKBACK"],
        n_readings=Reading.objects.count(),
    )  # fmt: skip
    try:
        out_dir = run.artifact_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        frame = F.build_frame(run.period, run.horizon)
        rows = F.training_rows(frame)
        tr, va, te, train_end, val_end = F.date_split(rows)
        cols = frame.feature_columns
        (out_dir / "features.json").write_text(json.dumps(cols), encoding="utf-8")

        clf_results, fitted = train_classifiers(tr, va, te, cols, out_dir)
        best = max(CLASSIFIERS, key=lambda k: clf_results[k]["validation_macro_f1"])
        lstm_results, lstm_rows = train_lstm(frame, tr, va, te, train_end, run.lookback, out_dir)

        def dist(part):
            return {F.LABELS[i]: int((part["target_level"] == i).sum()) for i in CLASSES}

        run.metrics = {
            "split": {
                "train": {"rows": len(tr), "classes": dist(tr), "until": str(train_end)},
                "validation": {"rows": len(va), "classes": dist(va), "until": str(val_end)},
                "test": {"rows": len(te), "classes": dist(te), "from_after": str(val_end)},
            },
            "classifiers": clf_results,
            "lstm": lstm_results,
            "alerts": alert_scores(te, fitted[best], lstm_rows),
            "selected_on": "validation macro F1",
        }
        run.train_end, run.val_end = str(train_end), str(val_end)
        run.active_classifier = best
        run.lstm_available = lstm_results.get("available", False)
        run.status = ModelRun.Status.SUCCEEDED
        run.finished_at = timezone.now()
        run.save()
        ModelRun.objects.exclude(pk=run.pk).update(is_active=False)
        run.is_active = True
        run.save(update_fields=["is_active"])
    except Exception as exc:  # surfaced on the Model Management page
        log.exception("Model training failed")
        run.status = ModelRun.Status.FAILED
        run.error = str(exc)
        run.finished_at = timezone.now()
        run.save()
    return run
