import csv
import io

from django.conf import settings

from system.conf import amp
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

NOTICE = "TEST COPY - Not an official compliance notice. Values are model outputs for decision support."

READING_HEAD = ["Station", "Parameter", "Unit", "Limit", "Basis", "Readings", "Min", "Mean", "Max", "Low", "Medium", "High (exceedances)", "Last sampled"]
PRED_HEAD = ["Station", "Parameter", "Unit", "Limit", "Period t ends", "Predicted period (t + h) ends", "Predicted risk", "Model", "LSTM forecast", "Persistence baseline", "Predicted on"]
ALERT_HEAD = ["Raised", "Type", "Station", "Parameter", "Date", "Value", "Reason", "Acknowledged", "By", "Action taken"]


def _reading_rows(rep):
    for r in rep.readings:
        p = r["parameter"]
        yield [r["station"].code, p.name, p.unit, p.limit_text(), p.limit_basis, r["n"], round(r["min"], p.decimals),
               round(r["mean"], p.decimals), round(r["max"], p.decimals), r["low"], r["medium"], r["high"],
               r["last"].sampled_on.isoformat()]  # fmt: skip


def _pred_rows(rep):
    for pr in rep.predictions:
        p = pr.parameter
        yield [pr.station.code, p.name, p.unit, p.limit_text(), pr.base_period.isoformat(), pr.target_period.isoformat(),
               pr.predicted_level.title(), pr.run.get_active_classifier_display(),
               "" if pr.forecast_value is None else round(pr.forecast_value, p.decimals),
               round(pr.persistence_value, p.decimals), timezone.localtime(pr.created_at).strftime("%Y-%m-%d %H:%M")]  # fmt: skip


def _alert_rows(rep):
    for a in rep.alerts:
        yield [timezone.localtime(a.created_at).strftime("%Y-%m-%d %H:%M"), a.get_kind_display(), a.station.code, a.parameter.name,
               a.reference_date.isoformat(), "" if a.value is None else round(a.value, a.parameter.decimals), a.reason,
               timezone.localtime(a.acknowledged_at).strftime("%Y-%m-%d %H:%M") if a.acknowledged_at else "Not yet",
               str(a.acknowledged_by or ""), a.action_taken]  # fmt: skip


def _header_lines(rep):
    lines = [[rep.title], [amp()["COMPANY"] + " · " + amp()["LOCATION"]],
             [f"Generated {timezone.localtime():%Y-%m-%d %H:%M}"]]  # fmt: skip
    if amp()["TEST_COPY"]:
        lines.append([NOTICE])
    return lines


def to_csv(rep):
    buf = io.StringIO()
    w = csv.writer(buf)
    for line in _header_lines(rep):
        w.writerow(line)
    for title, head, rows in (
        ("Readings summary", READING_HEAD, _reading_rows(rep)),
        ("Predicted risk levels", PRED_HEAD, _pred_rows(rep)),
        ("Alerts", ALERT_HEAD, _alert_rows(rep)),
    ):
        w.writerow([])
        w.writerow([title])
        w.writerow(head)
        w.writerows(rows)
    return "﻿" + buf.getvalue()  # BOM so Excel reads µ and ³ correctly


def to_xlsx(rep):
    wb = Workbook()
    navy = PatternFill("solid", fgColor="1B2A6B")
    for i, (title, head, rows) in enumerate(
        (("Readings", READING_HEAD, _reading_rows(rep)), ("Risk levels", PRED_HEAD, _pred_rows(rep)), ("Alerts", ALERT_HEAD, _alert_rows(rep)))
    ):
        ws = wb.active if i == 0 else wb.create_sheet()
        ws.title = title
        for line in _header_lines(rep):
            ws.append(line)
        ws["A1"].font = Font(bold=True, size=13)
        ws.append([])
        ws.append(head)
        hr = ws.max_row
        for cell in ws[hr]:
            cell.font, cell.fill = Font(bold=True, color="FFFFFF"), navy
        for row in rows:
            ws.append(row)
        ws.freeze_panes = ws.cell(row=hr + 1, column=1)
        for col in ws.columns:
            width = max((len(str(c.value)) for c in col[hr - 1:] if c.value is not None), default=8)
            ws.column_dimensions[col[0].column_letter].width = min(max(width + 2, 10), 60)
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
