"""Checks run on every upload before anything is stored.

Accepted CSV layouts (header names are case-insensitive):

  Wide:  station, date, ph, tss [mg/L], turbidity, ...
         One row per station and date; one column per parameter. A unit in
         [brackets] or (parentheses) after the column name is checked.
  Long:  station, date, parameter, value, unit
         One row per reading.

Each reading ends up as one of:
  valid    - stored when the officer clicks Store and predict
  missing  - empty cell, NA or "-"; counted, not stored
  (a blank cell for a parameter the station does not monitor is skipped)
  rejected - unknown station/parameter, bad date or unit, non-numeric,
             outside the plausible range, or a duplicate in the file
"""
import csv
import io
import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime

from django.utils import timezone

from .models import Parameter, Reading, Station

STATION_COLS = ("station", "station_code", "station_id", "monitoring_station")
DATE_COLS = ("date", "sampled_on", "sampling_date", "sample_date", "datetime")
MISSING_TOKENS = {"", "na", "n/a", "nan", "-", "--", "null", "none", "nd"}
DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%d-%b-%Y", "%d %b %Y", "%b %d, %Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M")
# "tss [mg/L]", "tss (mg/L)", "noise [dB(A)]": the unit is everything inside the outer brackets.
HEADER_UNIT = re.compile(r"^(?P<name>[^\[(]+?)\s*[\[(](?P<unit>.*)[\])]\s*$")


class FileError(Exception):
    """The file cannot be read at all; the officer must fix and re-upload it."""


@dataclass
class Row:
    line: int
    station: str
    date: str
    parameter: str
    raw_value: str
    unit: str = ""
    status: str = "valid"  # valid | missing | rejected
    message: str = ""
    value: float | None = None
    risk: str | None = None
    replaces: bool = False
    station_id: int | None = None
    parameter_id: int | None = None
    iso_date: str | None = None


@dataclass
class Result:
    rows: list = field(default_factory=list)
    warnings: list = field(default_factory=list)

    def counts(self):
        c = {"valid": 0, "missing": 0, "rejected": 0}
        for r in self.rows:
            c[r.status] += 1
        return c


def parse_date(text):
    text = (text or "").strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _norm(h):
    return re.sub(r"\s+", "_", (h or "").strip().lower())


def read_csv(uploaded_file):
    raw = uploaded_file.read()
    if not raw:
        raise FileError("The file is empty.")
    for enc in ("utf-8-sig", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise FileError("The file is not a readable text CSV.")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(io.StringIO(text), dialect)
    rows = [r for r in reader if any(c.strip() for c in r)]
    if len(rows) < 2:
        raise FileError("The file has a header but no data rows.")
    return rows[0], rows[1:]


class Validator:
    def __init__(self, period_start=None, period_end=None):
        self.period_start, self.period_end = period_start, period_end
        self.stations = {s.code.lower(): s for s in Station.objects.filter(is_active=True).prefetch_related("parameters")}
        self.params = {}
        for p in Parameter.objects.all():
            self.params[p.key.lower()] = p
            self.params.setdefault(_norm(p.name), p)
        self.today = timezone.localdate()

    # -- entry points ------------------------------------------------------
    def validate_csv(self, uploaded_file):
        header, body = read_csv(uploaded_file)
        cols = [_norm(h) for h in header]
        s_idx = next((cols.index(c) for c in STATION_COLS if c in cols), None)
        d_idx = next((cols.index(c) for c in DATE_COLS if c in cols), None)
        if s_idx is None or d_idx is None:
            raise FileError(
                "The header needs a station column (station) and a date column (date). "
                f"Found: {', '.join(header)}"
            )
        result = Result()
        if "parameter" in cols and "value" in cols:
            p_idx, v_idx = cols.index("parameter"), cols.index("value")
            u_idx = cols.index("unit") if "unit" in cols else None
            for n, r in enumerate(body, start=2):
                cell = lambda i: r[i].strip() if i is not None and i < len(r) else ""  # noqa: E731
                result.rows.append(
                    Row(n, cell(s_idx), cell(d_idx), cell(p_idx), cell(v_idx), unit=cell(u_idx))
                )
        else:
            param_cols = []
            for i, h in enumerate(header):
                if i in (s_idx, d_idx):
                    continue
                m = HEADER_UNIT.match(h.strip())
                name, unit = (m["name"], m["unit"]) if m else (h, "")
                if _norm(name) in self.params:
                    param_cols.append((i, _norm(name), unit.strip()))
                else:
                    result.warnings.append(f"Column '{h}' is not a known parameter and was ignored.")
            if not param_cols:
                raise FileError("No column matches a known parameter. Check the header against the template.")
            for n, r in enumerate(body, start=2):
                station = r[s_idx].strip() if s_idx < len(r) else ""
                day = r[d_idx].strip() if d_idx < len(r) else ""
                for i, key, unit in param_cols:
                    value = r[i].strip() if i < len(r) else ""
                    result.rows.append(Row(n, station, day, key, value, unit=unit))
        self._check(result)
        return result

    def validate_manual(self, station, day, values):
        """values: {parameter_key: text}"""
        result = Result()
        for key, text in values.items():
            p = self.params.get(key)
            result.rows.append(Row(1, station.code, day.isoformat(), key, text or "", unit=p.unit if p else ""))
        self._check(result)
        return result

    # -- checks ------------------------------------------------------------
    def _check(self, result):
        seen = {}
        for row in result.rows:
            self._check_row(row)
        result.rows = [r for r in result.rows if r.status != "skip"]
        for row in result.rows:
            if row.status == "valid":
                k = (row.station_id, row.parameter_id, row.iso_date)
                if k in seen:
                    row.status, row.message = "rejected", f"Duplicate of line {seen[k]} in this file."
                else:
                    seen[k] = row.line
        self._mark_replacements([r for r in result.rows if r.status == "valid"])

    def _reject(self, row, msg):
        row.status, row.message = "rejected", msg

    def _check_row(self, row):
        blank = row.raw_value.strip().lower() in MISSING_TOKENS
        station = self.stations.get(row.station.lower())
        if not station:
            if blank:
                row.status = "skip"
                return
            return self._reject(row, f"Unknown station code '{row.station}'.")
        row.station_id = station.pk
        param = self.params.get(_norm(row.parameter))
        if not param:
            return self._reject(row, f"Unknown parameter '{row.parameter}'.")
        row.parameter, row.parameter_id = param.key, param.pk
        if param not in station.parameters.all():
            if blank:  # wide files leave columns of other stations empty
                row.status = "skip"
                return
            return self._reject(row, f"{param.name} is not monitored at {station.code}.")
        day = parse_date(row.date)
        if not day:
            return self._reject(row, f"Date '{row.date}' not recognised. Use YYYY-MM-DD.")
        row.iso_date = day.isoformat()
        if day > self.today:
            return self._reject(row, "Date is in the future.")
        if (self.period_start and day < self.period_start) or (self.period_end and day > self.period_end):
            return self._reject(row, "Date is outside the monitoring period given for this upload.")
        if row.unit and not param.accepts_unit(row.unit):
            return self._reject(row, f"Unit '{row.unit}' does not match the expected unit {param.unit}.")
        row.unit = param.unit
        text = row.raw_value.strip().replace(",", "")
        if text.lower() in MISSING_TOKENS:
            row.status, row.message = "missing", "No value."
            return
        note = ""
        if text.startswith("<"):
            # Below the detection limit: stored as half the limit, a common convention.
            try:
                text = str(float(text[1:]) / 2)
                note = "Below detection limit; stored as half the detection limit."
            except ValueError:
                pass
        try:
            value = float(text)
        except ValueError:
            return self._reject(row, f"'{row.raw_value}' is not a number.")
        if not (param.valid_min <= value <= param.valid_max):
            return self._reject(
                row,
                f"Value outside the plausible range {param.fmt(param.valid_min)}–{param.fmt(param.valid_max)} "
                f"{param.unit}. Check the unit.",
            )
        row.value, row.message = value, note
        row.risk = param.risk_level(value)

    def _mark_replacements(self, rows):
        if not rows:
            return
        dates = {r.iso_date for r in rows}
        existing = set(
            Reading.objects.filter(sampled_on__in=dates).values_list("station_id", "parameter_id", "sampled_on")
        )
        for r in rows:
            if (r.station_id, r.parameter_id, date.fromisoformat(r.iso_date)) in existing:
                r.replaces = True
                r.message = (r.message + " Replaces the stored reading for this date.").strip()


def rows_as_json(result, max_problems=1000, max_valid=200):
    """Rows kept on the batch for display. The full file stays on disk."""
    keep, n_valid, n_bad = [], 0, 0
    for r in result.rows:
        if r.status == "valid":
            n_valid += 1
            if n_valid > max_valid:
                continue
        else:
            n_bad += 1
            if n_bad > max_problems:
                continue
        keep.append(asdict(r))
    return keep


def valid_rows(result):
    return [asdict(r) for r in result.rows if r.status == "valid"]
