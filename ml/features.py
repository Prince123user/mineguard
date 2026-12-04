"""Turn stored readings into model rows, shared by training and live prediction.

One row = one station, one regulated parameter, one monitoring period t.
Features describe period t and earlier only. The label is the risk level
of the NEXT period (t + h), so the models predict a future outcome instead
of restating the current reading.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from monitoring.models import RISK_ORDER, Medium, Parameter, Reading, Station

PANDAS_FREQ = {"D": "D", "W": "W-SUN", "M": "M", "Q": "Q"}
SEASON_LENGTH = {"D": 365, "W": 52, "M": 12, "Q": 4}
MEDIA = [Medium.WATER, Medium.AIR, Medium.NOISE]

LABELS = ["low", "medium", "high"]  # class 0, 1, 2

FEATURE_DESCRIPTIONS = {
    "margin_0": "Distance to limit, this period",
    "margin_1": "Distance to limit, 1 period before",
    "margin_2": "Distance to limit, 2 periods before",
    "margin_mean3": "Average distance to limit, last 3 periods",
    "margin_delta": "Change in distance to limit since last period",
    "level_0": "Risk level this period",
    "high_count6": "High-risk periods in the last 6",
    "medium_count6": "Medium-or-high periods in the last 6",
    "month_sin": "Season (month of target period, sine)",
    "month_cos": "Season (month of target period, cosine)",
    "is_water": "Parameter is a water parameter",
    "is_air": "Parameter is an air parameter",
    "is_noise": "Parameter is a noise parameter",
}


def describe_feature(name):
    if name in FEATURE_DESCRIPTIONS:
        return FEATURE_DESCRIPTIONS[name]
    if name.startswith("ctx_"):
        key, _, lag = name[4:].rpartition("_")
        p = Parameter.objects.filter(key=key).first()
        label = p.name if p else key
        return f"{label}, {'this period' if lag == '0' else f'{lag} period before'}"
    return name


@dataclass
class Frame:
    rows: pd.DataFrame  # one row per station/parameter/period t
    feature_columns: list
    periods: pd.PeriodIndex
    freq: str


def load_readings():
    qs = Reading.objects.values_list("station_id", "parameter_id", "sampled_on", "value")
    return pd.DataFrame(list(qs), columns=["station_id", "parameter_id", "sampled_on", "value"])


def _margin(p, v):
    lo, hi = p.lower_limit, p.upper_limit
    scale = (hi - lo) if (lo is not None and hi is not None) else abs(hi if hi is not None else lo) or 1.0
    parts = []
    if lo is not None:
        parts.append((v - lo) / scale)
    if hi is not None:
        parts.append((hi - v) / scale)
    return np.fmin.reduce(parts) if len(parts) > 1 else parts[0]


def _level(p, v):
    out = np.full(len(v), np.nan)
    ok = ~np.isnan(v)
    out[ok] = 0
    if p.warn_lower is not None:
        out[ok & (v < p.warn_lower)] = 1
    if p.warn_upper is not None:
        out[ok & (v > p.warn_upper)] = 1
    if p.lower_limit is not None:
        out[ok & (v < p.lower_limit)] = 2
    if p.upper_limit is not None:
        out[ok & (v > p.upper_limit)] = 2
    return out


def build_frame(freq="M", horizon=1, readings=None):
    """Aggregate readings to periods (mean per period) and build feature rows."""
    df = load_readings() if readings is None else readings
    params = {p.pk: p for p in Parameter.objects.all()}
    if df.empty:
        return Frame(pd.DataFrame(), [], pd.PeriodIndex([], freq=PANDAS_FREQ[freq]), freq)
    pfreq = PANDAS_FREQ[freq]
    df = df.copy()
    df["period"] = pd.to_datetime(df["sampled_on"]).dt.to_period(pfreq)
    agg = df.groupby(["station_id", "parameter_id", "period"], as_index=False)["value"].mean()
    periods = pd.period_range(agg["period"].min(), agg["period"].max(), freq=pfreq)

    # Site-wide context inputs: rainfall and operational data (no limits).
    ctx_ids = [pid for pid, p in params.items() if not p.is_regulated]
    ctx = (
        agg[agg["parameter_id"].isin(ctx_ids)]
        .groupby(["period", "parameter_id"])["value"]
        .mean()
        .unstack()
        .reindex(periods)
    )
    ctx_cols = {}
    for pid in ctx.columns:
        key = params[pid].key
        ctx_cols[f"ctx_{key}_0"] = ctx[pid].values
        ctx_cols[f"ctx_{key}_1"] = ctx[pid].shift(1).values

    station_params = set(Station.parameters.through.objects.values_list("station_id", "parameter_id"))
    frames = []
    for (sid, pid), g in agg.groupby(["station_id", "parameter_id"]):
        p = params[pid]
        if not p.is_regulated or (sid, pid) not in station_params:
            continue
        s = g.set_index("period")["value"].reindex(periods)
        v = s.values.astype(float)
        m = pd.Series(_margin(p, v))
        lvl = pd.Series(_level(p, v))
        target_periods = periods + horizon
        f = pd.DataFrame(
            {
                "station_id": sid,
                "parameter_id": pid,
                "period": periods,
                "target_period": target_periods,
                "value": v,
                "margin_0": m,
                "margin_1": m.shift(1),
                "margin_2": m.shift(2),
                "margin_mean3": m.rolling(3, min_periods=1).mean(),
                "margin_delta": m - m.shift(1),
                "level_0": lvl,
                "high_count6": (lvl == 2).astype(float).rolling(6, min_periods=1).sum(),
                "medium_count6": (lvl >= 1).astype(float).rolling(6, min_periods=1).sum(),
                "month_sin": np.sin(2 * np.pi * target_periods.month / 12),
                "month_cos": np.cos(2 * np.pi * target_periods.month / 12),
                **{f"is_{med}": float(p.medium == med) for med in MEDIA},
                **ctx_cols,
                # Targets: next period. NaN where t + h has no reading yet.
                "target_value": pd.Series(v).shift(-horizon),
                "target_level": lvl.shift(-horizon),
                # Seasonal-naive baseline: same period one season before the target.
                "seasonal_value": pd.Series(v).shift(SEASON_LENGTH[freq] - horizon),
            }
        )
        frames.append(f)
    rows = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    feature_cols = [
        "margin_0", "margin_1", "margin_2", "margin_mean3", "margin_delta", "level_0",
        "high_count6", "medium_count6", "month_sin", "month_cos",
        *[f"is_{med}" for med in MEDIA], *ctx_cols.keys(),
    ]  # fmt: skip
    return Frame(rows, feature_cols, periods, freq)


def training_rows(frame):
    """Rows usable for training: a reading at t and a known level at t + h."""
    r = frame.rows
    return r[r["margin_0"].notna() & r["target_level"].notna()].reset_index(drop=True)


def date_split(rows, train=0.70, val=0.15):
    """Split by target date: every validation row is later than every training
    row, and every test row later than every validation row."""
    periods = np.sort(rows["target_period"].unique())
    n = len(periods)
    if n < 12:
        raise ValueError(
            f"Only {n} monitoring periods have a next-period outcome; at least 12 are needed "
            "to split into training, validation and test sets by date."
        )
    train_end = periods[int(n * train) - 1]
    val_end = periods[int(n * (train + val)) - 1]
    tr = rows[rows["target_period"] <= train_end]
    va = rows[(rows["target_period"] > train_end) & (rows["target_period"] <= val_end)]
    te = rows[rows["target_period"] > val_end]
    return tr, va, te, train_end, val_end


def level_index(level):
    return RISK_ORDER[level]
