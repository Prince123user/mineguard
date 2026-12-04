"""Summary of readings, risk levels and alerts for a chosen period."""
from dataclasses import dataclass, field
from datetime import date

from django.db.models import Count, Max, Min
from django.db.models import Q

from alerts.models import Alert
from ml.models import ModelRun, Prediction
from monitoring.models import Reading, Station


@dataclass
class Report:
    start: date
    end: date
    station: Station | None
    readings: list = field(default_factory=list)
    predictions: list = field(default_factory=list)
    alerts: list = field(default_factory=list)
    run: ModelRun | None = None

    @property
    def title(self):
        where = self.station.code if self.station else "All stations"
        return f"AMP compliance summary · {where} · {self.start:%d %b %Y} – {self.end:%d %b %Y}"

    @property
    def totals(self):
        return {
            "readings": sum(r["n"] for r in self.readings),
            "exceedances": sum(r["high"] for r in self.readings),
            "alerts": len(self.alerts),
            "open_alerts": sum(1 for a in self.alerts if a.is_open),
        }


def build(start, end, station=None):
    rep = Report(start, end, station, run=ModelRun.active())
    qs = Reading.objects.filter(sampled_on__range=(start, end)).select_related("station", "parameter")
    if station:
        qs = qs.filter(station=station)
    groups = {}
    for r in qs.order_by("station__sort_order", "parameter__sort_order", "sampled_on"):
        g = groups.setdefault(
            (r.station, r.parameter), {"station": r.station, "parameter": r.parameter, "values": [], "levels": [], "last": None}
        )
        g["values"].append(r.value)
        g["levels"].append(r.parameter.risk_level(r.value))
        g["last"] = r
    for g in groups.values():
        v = g.pop("values")
        lv = g.pop("levels")
        g.update(
            n=len(v), min=min(v), max=max(v), mean=sum(v) / len(v),
            low=lv.count("low"), medium=lv.count("medium"), high=lv.count("high"),
        )  # fmt: skip
        rep.readings.append(g)

    # Latest prediction per station/parameter made within the period.
    pq = Prediction.objects.filter(created_at__date__range=(start, end)).select_related("run", "station", "parameter")
    if station:
        pq = pq.filter(station=station)
    latest = {}
    for p in pq.order_by("created_at"):
        latest[(p.station_id, p.parameter_id)] = p
    rep.predictions = sorted(latest.values(), key=lambda p: (p.station.sort_order, p.parameter.sort_order))

    aq = Alert.objects.filter(
        Q(created_at__date__range=(start, end)) | Q(reference_date__range=(start, end))
    ).select_related("station", "parameter", "acknowledged_by")
    if station:
        aq = aq.filter(station=station)
    rep.alerts = list(aq.order_by("created_at"))
    return rep
