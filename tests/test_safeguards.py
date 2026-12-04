"""Tests for the rules the system concept depends on."""
import io
from datetime import date, timedelta

from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.models import Role, User
from alerts.models import Alert
from audit.models import AuditLog
from ml import features as F
from monitoring.models import Parameter, Reading, Station
from monitoring.validation import Validator


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        # The parameter catalogue is loaded by migration; stations are added by an administrator.
        for code, medium, keys in (
            ("SW-1", "water", ["ph", "tss", "turbidity", "cr6"]),
            ("SW-2", "water", ["ph", "tss", "turbidity", "cr6"]),
            ("SW-3", "water", ["ph", "tss", "turbidity", "cr6"]),
            ("AQ-1", "air", ["pm10", "tsp"]),
            ("NM-1", "noise", ["noise"]),
        ):
            st = Station.objects.create(code=code, name=code, medium=medium)
            st.parameters.set(Parameter.objects.filter(key__in=keys))
        cls.users = {
            r: User.objects.create_user(f"{r}@t.local", "Test-pass-12345", role=r) for r in (Role.ADMIN, Role.OFFICER, Role.VIEWER)
        }

    def client_for(self, role):
        self.client.force_login(self.users[role])
        return self.client


class LabelRule(Base):
    def test_two_sided_ph(self):
        ph = Parameter.objects.get(key="ph")  # 6.5–9.0, cutoffs 6.8 / 8.7
        self.assertEqual(ph.risk_level(7.2), "low")
        self.assertEqual(ph.risk_level(6.7), "medium")
        self.assertEqual(ph.risk_level(8.8), "medium")
        self.assertEqual(ph.risk_level(6.4), "high")
        self.assertEqual(ph.risk_level(9.1), "high")

    def test_upper_only_and_unregulated(self):
        tss = Parameter.objects.get(key="tss")  # ≤ 80, cutoff 64
        self.assertEqual([tss.risk_level(v) for v in (50, 70, 81)], ["low", "medium", "high"])
        self.assertEqual(tss.risk_level(80), "medium")  # at the limit is still within it
        self.assertIsNone(Parameter.objects.get(key="rainfall").risk_level(500))

    def test_margin_sign(self):
        tss = Parameter.objects.get(key="tss")
        self.assertGreater(tss.margin(40), 0)
        self.assertLess(tss.margin(90), 0)


class NoCircularLabelsNoLeakage(Base):
    def _series(self, months=30):
        sw = Station.objects.get(code="SW-2")
        tss = Parameter.objects.get(key="tss")
        start = date(2023, 1, 15)
        for i in range(months):
            d = date(start.year + (start.month - 1 + i) // 12, (start.month - 1 + i) % 12 + 1, 15)
            Reading.objects.create(station=sw, parameter=tss, sampled_on=d, value=30 + 2 * i)
        return sw, tss

    def test_label_is_next_period(self):
        sw, tss = self._series()
        frame = F.build_frame("M", 1)
        rows = frame.rows[(frame.rows.station_id == sw.pk) & (frame.rows.parameter_id == tss.pk)].reset_index(drop=True)
        for i in range(len(rows) - 1):
            self.assertEqual(rows.loc[i, "target_value"], rows.loc[i + 1, "value"])
            self.assertEqual(rows.loc[i, "target_level"], rows.loc[i + 1, "level_0"])
        self.assertTrue(rows.iloc[-1:]["target_level"].isna().all())  # last period has no future yet

    def test_features_do_not_use_the_future(self):
        sw, tss = self._series()
        before = F.build_frame("M", 1).rows
        Reading.objects.filter(parameter=tss, sampled_on__gte=date(2024, 6, 1)).update(value=500)
        after = F.build_frame("M", 1).rows
        cols = F.build_frame("M", 1).feature_columns
        early_b = before[before["period"].astype(str) < "2024-06"][cols]
        early_a = after[after["period"].astype(str) < "2024-06"][cols]
        self.assertTrue(early_b.equals(early_a))

    def test_date_split_is_ordered(self):
        self._series(40)
        rows = F.training_rows(F.build_frame("M", 1))
        tr, va, te, train_end, val_end = F.date_split(rows)
        self.assertLess(tr.target_period.max(), va.target_period.min())
        self.assertLess(va.target_period.max(), te.target_period.min())


class Validation(Base):
    def _csv(self, text):
        return Validator().validate_csv(io.BytesIO(text.encode()))

    def test_checks(self):
        future = (timezone.localdate() + timedelta(days=5)).isoformat()
        r = self._csv(
            "station,date,parameter,value,unit\n"
            "SW-1,2025-01-10,tss,20,mg/L\n"
            "SW-1,2025-01-10,tss,21,mg/L\n"      # duplicate
            "SW-1,2025-01-11,tss,20,g/L\n"       # wrong unit
            "SW-1,2025-01-12,ph,15,pH units\n"   # implausible
            "SW-1,2025-01-13,cr6,,mg/L\n"        # missing
            f"SW-1,{future},tss,20,mg/L\n"       # future
            "XX-1,2025-01-10,tss,20,mg/L\n"      # unknown station
            "SW-1,2025-01-14,cr6,<0.002,mg/L\n"  # below detection limit
        )
        status = [row.status for row in r.rows]
        self.assertEqual(status, ["valid", "rejected", "rejected", "rejected", "missing", "rejected", "rejected", "valid"])
        self.assertAlmostEqual(r.rows[-1].value, 0.001)

    def test_wide_layout_with_units_in_header(self):
        r = self._csv("station,date,noise [dB(A)],tss (mg/L)\nNM-1,2025-01-10,66.2,\nSW-1,2025-01-10,,25\n")
        self.assertEqual([(x.parameter, x.status) for x in r.rows], [("noise", "valid"), ("tss", "valid")])
        self.assertEqual(r.warnings, [])


class RolesAndAudit(Base):
    def test_access_matrix(self):
        expect = {
            Role.VIEWER: {"/": 200, "/predictions/": 200, "/reports/": 200, "/upload/": 403, "/alerts/": 403, "/thresholds/": 403},
            Role.OFFICER: {"/upload/": 200, "/alerts/": 200, "/users/": 403, "/audit/": 403, "/predictions/models/": 403},
            Role.ADMIN: {"/users/": 200, "/audit/": 200, "/thresholds/": 200, "/predictions/models/": 200},
        }
        for role, pages in expect.items():
            c = self.client_for(role)
            for url, code in pages.items():
                self.assertEqual(c.get(url).status_code, code, f"{role} {url}")

    def test_login_required(self):
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_acknowledge_is_logged_and_needs_action(self):
        sw, tss = Station.objects.get(code="SW-2"), Parameter.objects.get(key="tss")
        a = Alert.objects.create(kind="exceedance", station=sw, parameter=tss, reference_date=date(2026, 1, 1), value=99, reason="x")
        c = self.client_for(Role.OFFICER)
        c.post(f"/alerts/{a.pk}/", {"action_taken": ""})
        a.refresh_from_db()
        self.assertIsNone(a.acknowledged_at)
        c.post(f"/alerts/{a.pk}/", {"action_taken": "Resampled the outlet"})
        a.refresh_from_db()
        self.assertIsNotNone(a.acknowledged_at)
        log = AuditLog.objects.get(action="alert.acknowledged")
        self.assertEqual(log.user, self.users[Role.OFFICER])

    def test_audit_log_is_append_only(self):
        e = AuditLog.objects.create(action="x")
        with self.assertRaises(ValueError):
            e.save()
        with self.assertRaises(ValueError):
            e.delete()

    def test_threshold_change_is_logged(self):
        c = self.client_for(Role.ADMIN)
        p = Parameter.objects.get(key="tss")
        data = {f: getattr(p, f) if getattr(p, f) is not None else "" for f in
                ["lower_limit", "warn_lower", "warn_upper", "upper_limit", "limit_basis", "averaging", "valid_min", "valid_max", "unit_aliases", "notes"]}
        data["upper_limit"] = 100
        c.post("/thresholds/tss/", data)
        self.assertEqual(Parameter.objects.get(key="tss").upper_limit, 100)
        self.assertIn("upper_limit", AuditLog.objects.get(action="threshold.updated").details["changes"])


@override_settings(AMP={**__import__("django.conf").conf.settings.AMP, "ALERT_LOOKBACK_DAYS": 90})
class AlertRules(Base):
    def test_old_exceedances_do_not_alert(self):
        from alerts.services import raise_exceedance_alerts

        sw, tss = Station.objects.get(code="SW-2"), Parameter.objects.get(key="tss")
        old = Reading.objects.create(station=sw, parameter=tss, sampled_on=date(2020, 1, 1), value=200)
        new = Reading.objects.create(station=sw, parameter=tss, sampled_on=timezone.localdate(), value=200)
        raised = raise_exceedance_alerts([old, new])
        self.assertEqual([a.reading for a in raised], [new])


class RealSystem(TestCase):
    def test_first_run_setup_creates_admin_then_closes(self):
        self.assertRedirects(self.client.get("/"), "/setup/", fetch_redirect_response=False)
        r = self.client.post("/setup/", {"first_name": "Ana", "last_name": "Cruz", "email": "ana@ctp.com",
                                         "position": "", "password": "Strong-pass-2026", "confirm": "Strong-pass-2026"})
        self.assertRedirects(r, "/", fetch_redirect_response=False)
        self.assertTrue(User.objects.get(email="ana@ctp.com").is_admin)
        self.client.logout()
        self.assertRedirects(self.client.get("/setup/"), "/login/", fetch_redirect_response=False)

    def test_catalogue_loaded_without_demo_stations(self):
        self.assertTrue(Parameter.objects.filter(key="tss", verified=False).exists())
        self.assertFalse(Station.objects.exists())

    def test_login_lockout(self):
        from django.core.cache import cache

        cache.clear()
        User.objects.create_user("o@ctp.com", "Right-pass-2026", role=Role.OFFICER)
        for _ in range(5):
            self.client.post("/login/", {"username": "o@ctp.com", "password": "wrong"})
        r = self.client.post("/login/", {"username": "o@ctp.com", "password": "Right-pass-2026"})
        self.assertContains(r, "Too many failed attempts")
        self.assertFalse("_auth_user_id" in self.client.session)
        cache.clear()

    def test_station_and_settings_changes_are_audited(self):
        admin = User.objects.create_user("a@ctp.com", "Right-pass-2026", role=Role.ADMIN)
        self.client.force_login(admin)
        tss = Parameter.objects.get(key="tss")
        self.client.post("/stations/new/", {"code": "sw-9", "name": "New outlet", "medium": "water",
                                            "description": "", "parameters": [tss.pk], "is_active": "on", "sort_order": 0})
        self.assertTrue(Station.objects.filter(code="SW-9").exists())
        self.assertTrue(AuditLog.objects.filter(action="station.created").exists())
        from system.models import Configuration

        data = {f.name: getattr(Configuration.load(), f.name) for f in Configuration._meta.concrete_fields
                if f.name not in ("id", "updated_at", "updated_by")}
        data["test_copy"] = "on"
        self.client.post("/settings/", data)
        self.assertTrue(Configuration.load().test_copy)
        self.assertIn("test_copy", AuditLog.objects.get(action="system.settings_updated").details["changes"])


class NoticeSwitch(TestCase):
    def test_notice_hidden_by_default_and_shown_when_on(self):
        from system.models import Configuration

        u = User.objects.create_user("v@ctp.com", "Right-pass-2026", role=Role.VIEWER)
        self.client.force_login(u)
        self.assertNotContains(self.client.get("/"), "not official compliance notices")
        c = Configuration.load()
        c.test_copy = True
        c.save()
        self.assertContains(self.client.get("/"), "not official compliance notices")


class DashboardFigures(Base):
    def test_compliance_and_monthly_counts(self):
        from monitoring import dashboard_stats as S

        sw, tss = Station.objects.get(code="SW-1"), Parameter.objects.get(key="tss")  # ≤ 80, cutoff 64
        first = timezone.localdate().replace(day=1)
        for code, value in (("SW-1", 120), ("SW-2", 70), ("SW-3", 20)):  # high, medium, low
            Reading.objects.create(station=Station.objects.get(code=code), parameter=tss, sampled_on=first, value=value)
        c = S.compliance()
        self.assertEqual((c["month"]["n"], c["month"]["exceed"], c["month"]["rate"]), (3, 1, 66.7))
        self.assertEqual(S.compliance(station=sw)["month"]["rate"], 0.0)
        m = S.monthly_exceedances()
        self.assertEqual((m["high"][-1], m["medium"][-1], m["total"][-1], len(m["labels"])), (1, 1, 3, 12))

    def test_overdue_sampling(self):
        from monitoring import dashboard_stats as S

        sw, tss = Station.objects.get(code="SW-1"), Parameter.objects.get(key="tss")
        today = timezone.localdate()
        for d in (100, 90, 80):  # every 10 days, last one 80 days ago
            Reading.objects.create(station=sw, parameter=tss, sampled_on=today - timedelta(days=d), value=10)
        rows = {(r["station"].code, r["parameter"].key): r for r in S.overdue_sampling()}
        self.assertEqual((rows[("SW-1", "tss")]["expected"], rows[("SW-1", "tss")]["days"]), (10, 80))
        self.assertIsNone(rows[("SW-1", "ph")]["last"])  # never sampled

    def test_alert_response_and_dashboard_renders(self):
        from monitoring import dashboard_stats as S

        sw, tss = Station.objects.get(code="SW-1"), Parameter.objects.get(key="tss")
        a = Alert.objects.create(kind="exceedance", station=sw, parameter=tss, reference_date=timezone.localdate(), reason="x")
        Alert.objects.filter(pk=a.pk).update(acknowledged_at=a.created_at + timedelta(hours=6))
        r = S.alert_response()
        self.assertEqual((r["n"], r["avg"], r["within"], r["open"]), (1, 6.0, 100, 0))
        for role in (Role.ADMIN, Role.OFFICER, Role.VIEWER):
            resp = self.client_for(role).get("/")
            self.assertContains(resp, "Compliance rate")
            self.assertContains(resp, "Overdue sampling")
            self.assertEqual("Alert response" in resp.content.decode(), role != Role.VIEWER)
