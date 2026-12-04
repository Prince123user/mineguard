# MineGuard — What Needs to Improve

Track progress against the **System Concept** document and thesis requirements.  
Legend: `[ ]` not started · `[~]` partial · `[x]` done

---

## P0 — Critical for thesis defense

### Data layer (MySQL)

- [x] Import and use `database/schema.sql` via `install.php`.
- [x] PHP data access layer (`includes/repositories.php`).
- [x] Pages use DB with fallback to sample data when MySQL offline.
- [x] Seed script: `database/seed.sql` + `parameter_thresholds.sql`.

### Authentication and RBAC

- [x] No auto-login bypass; `auth_require_login()` on app pages.
- [x] `login.php` / `logout.php` with sessions and `password_verify`.
- [x] Role permissions in `includes/permissions.php` (nav + `require_permission`).
- [x] `audit_logs` on login, logout, upload, predict, alerts, reports.

### Data upload and validation

- [x] CSV upload parsing.
- [x] Validation vs `parameter_thresholds` (required + min/max).
- [x] Persist to `monitoring_records` on successful predict.
- [~] Manual encoding covers core water/air/noise/tailings/weather fields; Excel not yet.

### Machine learning (real models)

- [x] `ml-service/train_models.py` — synthetic data, RF/DT/LR, saves joblib + `metrics.json`.
- [~] LSTM training not implemented (heuristic exceedance in Flask).
- [x] Flask loads RF and uses feature importance when model present.
- [x] Admin **Sync metrics to DB** on Model Comparison page.

### Risk fusion and explainability

- [x] Fusion in PHP config + Python (`w1`/`w2`).
- [ ] Thesis justification for weights/thresholds (documentation task).
- [x] RF feature importance → `predictions.explanation_json` when model loaded.
- [x] Site detail reads explanation from latest prediction.

### Alerts

- [x] Auto-create alerts on High risk / high LSTM prob after predict.
- [x] Acknowledge / mark all read persisted in DB.
- [ ] Email/SMS (PHPMailer) optional.

### Reports

- [~] Generate HTML (PDF-labeled) and CSV (Excel-labeled); stored under `storage/reports/`.
- [ ] True PDF via Dompdf/TCPDF; true XLSX via PhpSpreadsheet.

---

## P1 — High priority

### Preprocessing and features

- [ ] Python preprocessing pipeline (imputation, scaling, feature engineering).
- [ ] Time-aware train split in training script (currently random stratified on synthetic data).

### Site detail and compliance context

- [x] Parameters / Inspections / History tabs on `site.php` (DB-backed).
- [x] TSS chart limit from `parameter_thresholds`.
- [ ] Full CRUD for inspections/violations/permits.
- [ ] Cite regulations in thesis + admin UI for thresholds.

### Dashboard

- [x] KPIs from DB when connected.
- [ ] Risk ranking filter buttons (UI only).
- [ ] Risk heatmap layer.

### Forecasts module

- [x] `forecasts` table + update on prediction.
- [ ] LSTM-backed forecast series on site chart (still sample chart data).

### Model lifecycle

- [~] Manual retrain (`train_models.py`) + metrics sync.
- [ ] Deploy selected version / model registry UI.

### PHP ↔ Python integration

- [x] cURL predict with labeled `source` in audit meta.
- [ ] Clear user-facing banner when ML service unavailable.

---

## P2 — Quality, UX, architecture

- [ ] Single UI stack (PHP primary; React optional).
- [ ] Mobile sidebar toggle.
- [ ] CSRF on forms; upload hardening.
- [ ] Functional tests + SUS usability study.
- [ ] `docs/LIMITATIONS.md` for synthetic data.

---

## P3 — Nice to have

- [ ] IoT ingest, Composer packages, Laravel refactor.

---

## Quick start after pull

1. XAMPP: Apache + MySQL → open `http://localhost/mineguard/install.php` → **Run install**.
2. Login: `officer@mineguard.local` / `MineGuard123!`
3. Optional ML: `pip install -r ml-service/requirements.txt` → `python ml-service/train_models.py` → start `python ml-service/app.py` → login as admin → **Sync metrics to DB**.
