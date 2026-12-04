"""Extra dashboard figures: compliance rate, monthly exceedances, overdue
sampling and alert response time."""
from collections import defaultdict
from datetime import date, timedelta
from statistics import median

from django.utils import timezone

from alerts.models import Alert
from system.conf import amp

from .models import Parameter, Reading, Station


def _month_start(d):
    return d.replace(day=1)


def _add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    return date(d.year + y, m + 1, 1)


def _regulated_readings(since, station=None, parameter=None):
    params = {p.pk: p for p in Parameter.objects.all() if p.is_regulated}
    if parameter:
        params = {k: v for k, v in params.items() if k == parameter.pk}
    qs = Reading.objects.filter(sampled_on__gte=since, parameter_id__in=params, station__is_active=True)
    if station:
        qs = qs.filter(station=station)
    for pid, day, value in qs.values_list("parameter_id", "sampled_on", "value").iterator():
        yield day, params[pid].risk_level(value)


def compliance(station=None, parameter=None):
    """Share of readings within the limit (low or medium) this month and this quarter."""
    today = timezone.localdate()
    month = _month_start(today)
    quarter = date(today.year, 3 * ((today.month - 1) // 3) + 1, 1)
    counts = {"month": [0, 0], "quarter": [0, 0]}  # [within, total]
    for day, level in _regulated_readings(quarter, station, parameter):
        for key, start in (("month", month), ("quarter", quarter)):
            if day >= start:
                counts[key][1] += 1
                counts[key][0] += level != "high"

    def pct(within, total):
        return round(100 * within / total, 1) if total else None

    q = (today.month - 1) // 3 + 1
    return {
        "month": {"rate": pct(*counts["month"]), "n": counts["month"][1], "label": today.strftime("%B %Y"),
                  "exceed": counts["month"][1] - counts["month"][0]},
        "quarter": {"rate": pct(*counts["quarter"]), "n": counts["quarter"][1], "label": f"Q{q} {today.year}",
                    "exceed": counts["quarter"][1] - counts["quarter"][0]},
    }  # fmt: skip


def monthly_exceedances(station=None, parameter=None, months=12):
    """High and medium readings per month, for the last `months` months."""
    first = _add_months(_month_start(timezone.localdate()), -(months - 1))
    keys = [_add_months(first, i) for i in range(months)]
    high, medium, total = defaultdict(int), defaultdict(int), defaultdict(int)
    for day, level in _regulated_readings(first, station, parameter):
        k = _month_start(day)
        total[k] += 1
        if level == "high":
            high[k] += 1
        elif level == "medium":
            medium[k] += 1
    return {
        "labels": [k.strftime("%b %Y") for k in keys],
        "high": [high[k] for k in keys],
        "medium": [medium[k] for k in keys],
        "total": [total[k] for k in keys],
        "any": any(total.values()),
    }


def overdue_sampling(station=None):
    """Station–parameter pairs not sampled within their usual interval.

    The usual interval is the median gap between that pair's past readings
    (31 days if there are too few). A pair is overdue when the time since its
    last reading exceeds 1.5 × that interval, or it has never been sampled.
    """
    today = timezone.localdate()
    stations = Station.objects.filter(is_active=True).prefetch_related("parameters")
    if station:
        stations = stations.filter(pk=station.pk)
    dates = defaultdict(list)
    qs = Reading.objects.filter(station__in=stations).order_by("sampled_on")
    for sid, pid, day in qs.values_list("station_id", "parameter_id", "sampled_on").iterator():
        dates[(sid, pid)].append(day)
    out = []
    for s in stations:
        for p in s.parameters.all():
            ds = dates.get((s.pk, p.pk), [])
            if not ds:
                out.append({"station": s, "parameter": p, "last": None, "days": None, "expected": None})
                continue
            gaps = [(b - a).days for a, b in zip(ds, ds[1:]) if (b - a).days > 0][-24:]
            expected = max(int(median(gaps)), 1) if len(gaps) >= 2 else 31
            days = (today - ds[-1]).days
            if days > expected * 1.5:
                out.append({"station": s, "parameter": p, "last": ds[-1], "days": days, "expected": expected})
    out.sort(key=lambda r: (r["days"] is not None, -(r["days"] or 0)))
    return out


def alert_response(days=90):
    """How quickly alerts were acknowledged in the last `days` days."""
    since = timezone.now() - timedelta(days=days)
    window = amp()["ALERT_REMINDER_HOURS"]
    acked = list(
        Alert.objects.filter(acknowledged_at__isnull=False, created_at__gte=since).values_list("created_at", "acknowledged_at")
    )
    hours = [(b - a).total_seconds() / 3600 for a, b in acked]
    open_qs = Alert.objects.filter(acknowledged_at__isnull=True)
    overdue = open_qs.filter(created_at__lte=timezone.now() - timedelta(hours=window)).count()
    return {
        "n": len(hours),
        "avg": round(sum(hours) / len(hours), 1) if hours else None,
        "median": round(median(hours), 1) if hours else None,
        "within": round(100 * sum(h <= window for h in hours) / len(hours)) if hours else None,
        "window": window,
        "open": open_qs.count(),
        "overdue": overdue,
        "days": days,
    }
