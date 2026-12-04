from datetime import date, timedelta

from django import forms
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from accounts.formstyle import Styled
from accounts.permissions import require
from audit.models import AuditLog
from monitoring.models import Station

from . import builder, exporters


class ReportForm(Styled, forms.Form):
    start = forms.DateField(label="From", widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(label="To", widget=forms.DateInput(attrs={"type": "date"}))
    station = forms.ModelChoiceField(
        queryset=Station.objects.filter(is_active=True), required=False, empty_label="All stations",
        to_field_name="code",
    )  # fmt: skip

    def clean(self):
        c = super().clean()
        if c.get("start") and c.get("end") and c["start"] > c["end"]:
            raise forms.ValidationError("The period ends before it starts.")
        return c


@require("export_reports")
def reports(request):
    today = timezone.localdate()
    first = date(today.year, today.month, 1)
    initial = {"start": (first - timedelta(days=1)).replace(day=1), "end": first - timedelta(days=1)}
    form = ReportForm(request.GET or None, initial=initial)
    rep = None
    if form.is_valid():
        d = form.cleaned_data
        rep = builder.build(d["start"], d["end"], d["station"])
        fmt = request.GET.get("export")
        if fmt in ("csv", "xlsx", "print"):
            AuditLog.record(
                request, "report.exported",
                details={"format": fmt, "from": d["start"], "to": d["end"], "station": d["station"].code if d["station"] else "all"},
            )  # fmt: skip
            stem = f"AMP_report_{d['start']:%Y%m%d}_{d['end']:%Y%m%d}" + (f"_{d['station'].code}" if d["station"] else "")
            if fmt == "csv":
                resp = HttpResponse(exporters.to_csv(rep), content_type="text/csv; charset=utf-8")
                resp["Content-Disposition"] = f'attachment; filename="{stem}.csv"'
                return resp
            if fmt == "xlsx":
                resp = HttpResponse(
                    exporters.to_xlsx(rep),
                    content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
                resp["Content-Disposition"] = f'attachment; filename="{stem}.xlsx"'
                return resp
            return render(request, "reports/print.html", {"rep": rep, "generated": timezone.localtime()})
    q = request.GET.copy()
    q.pop("export", None)
    return render(request, "reports/reports.html", {"form": form, "rep": rep, "query": q.urlencode()})
