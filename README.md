# AMP Compliance Risk Monitor

Web system that predicts the environmental compliance risk of each monitored
parameter at the next monitoring period (t + h) and warns users before a
DENR (DAO 2016-08) or ECC limit is exceeded. Built for the Adlay Mining
Project (AMP) of CTP Construction and Mining Corporation, Barangay Adlay,
Carrascal, Surigao del Sur.

Data is uploaded (CSV or manual entry); there are no live sensors. IoT
connection is future work.

## Stack

Python · Django 5.2 · MySQL/MariaDB (XAMPP) · pandas, NumPy, scikit-learn,
TensorFlow/Keras · Waitress (web server) and WhiteNoise (static files) ·
Bootstrap 5 and Chart.js (served locally from `static/vendor/`) · fonts Barlow
Condensed and Inter (Google Fonts, with system-font fallback).

The old PHP/Flask prototype is kept, untouched, in `legacy/`.

## Installation (Windows, XAMPP)

1. Start **MySQL** in the XAMPP Control Panel.
2. Create the database (once):
   `C:\xampp\mysql\bin\mysql -u root -e "CREATE DATABASE amp_monitor CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"`
3. In this folder (once):

   ```
   python -m venv .venv
   .venv\Scripts\pip install -r requirements.txt
   ```
4. Double-click **`Start AMP Monitor.bat`** (or run `.venv\Scripts\python serve.py`).
   It applies any database changes, starts the server on <http://localhost:8000>
   and opens the browser. Keep the window open while the system is in use.

On a new database the first page is **first-run setup**, where you create the
administrator account. After that, the dashboard shows a setup checklist:

1. **Stations**: add AMP's monitoring stations and the parameters measured at each.
2. **Regulatory Thresholds**: verify each limit and medium-risk cutoff (see below).
   Add any parameter the ECC requires, such as another heavy metal.
3. **Users and Roles**: create officer and viewer accounts.
4. **Upload Data**: upload the historical monitoring records. A CSV template is on the Upload page.
5. **Model Management**: train the models. They need at least 12 monthly periods of history.

### Dashboard

Besides predicted risk, the dashboard shows the compliance rate (share of
readings within the limit) for this month and quarter, exceedances per month
over the last 12 months, overdue sampling (a station–parameter pair not sampled
within 1.5 × its usual interval, taken as the median gap between its past
readings), and alert response time over the last 90 days (officers and admins).
Administrators also see a reminder to retrain once the number of new readings
set in System Settings is reached. The station and parameter filters apply to
the compliance and monthly figures.

`serve.py` runs the Waitress production server and sends alert reminders every
15 minutes, so no scheduled task is needed. To let other computers on the
office network use it, set `AMP_HOST=0.0.0.0` and add this computer's address
to `AMP_ALLOWED_HOSTS`.

Apache does not run this app. `http://localhost/mineguard/` is redirected to
port 8000 by `.htaccess`, which also stops Apache serving the source code and
`var/` (secret key, uploads, logs).

Errors are logged to `var/logs/amp.log`. Back up the `amp_monitor` database and
the `var/` folder (trained models, uploaded files, secret key) together.

## Before the system is relied on

- **Limits are placeholders until verified.** The parameter catalogue loaded on
  installation (pH, TSS, turbidity, Cr(VI), PM10, TSP, noise, rainfall, ore
  hauled) has limits and cutoffs marked *Unverified*. An administrator must
  check each against DAO 2016-08 and the AMP ECC on **Regulatory Thresholds**
  and tick *Verified*. Air (NAAQGV) and noise (NPCC) limits come from other
  issuances and the ECC.
- **Test-copy mode** is off by default. When an administrator turns it on in
  **System Settings**, every screen, alert, email and report says alerts are
  not official compliance notices (the system concept asks for this while the
  system is being evaluated). Each change is written to the audit log.
- **Brand colours** are approximated from the CTPCMC logo (`static/css/amp.css`).
  Replace them if CTP supplies official values.
- Keep the system on the researchers' password-protected computers. Do not
  host it on an outside cloud without CTP's written approval.

## Roles

| Function | Officer | Viewer | Admin |
|---|:-:|:-:|:-:|
| Dashboard, predictions, reports (export) | ✓ | ✓ (view) | ✓ |
| Upload data, view and acknowledge alerts | ✓ | | ✓ |
| Stations, thresholds, users and roles, audit log, model management, system settings | | | ✓ |
| My account (profile, password) | ✓ | ✓ | ✓ |

Sign-in locks for 15 minutes after 5 failed attempts on one account (both
adjustable in System Settings). Users who forget their password ask an
administrator to reset it in Users and Roles.

## How it works

Upload (CSV or manual) → validation (station, parameter, date, unit, plausible
range, missing values, duplicates) → invalid files loop back to the officer →
valid readings stored → each reading checked against its limit (exceedance
alerts) → models predict t + h → high-risk prediction or forecast outside the
limit raises an early warning → dashboard + email → reminder if unopened →
acknowledgment with the action taken → everything written to the audit log.

### Prediction approach

- **Period.** Readings are averaged per station, parameter and month
  (`AMP_PERIOD`, default `M`); h = 1 period (`AMP_HORIZON`).
- **Label rule.** High = outside the limit; medium = past the medium-risk
  cutoff but within the limit; low = within the cutoff.
- **No circular labels.** Each row is labelled with the risk level of the
  *next* period. Features use period t and earlier only (distance to limit,
  recent levels, season, site rainfall and ore hauled).
- **No leakage.** Rows are split by target date into training (70%),
  validation (15%) and test (15%) periods before imputation or scaling. Those
  steps sit inside each model's pipeline and are fitted on training data only.
- **Classifiers** (random forest, decision tree, multinomial logistic
  regression). Settings are chosen on validation macro F1, then the models are
  refitted on training + validation and scored once on the test period. Reported:
  macro F1, high-risk recall, accuracy, precision, confusion matrix,
  majority-class and same-level baselines, and permutation importance (labelled
  as associations, not causes). The classifier with the best validation macro F1
  feeds the dashboard; an admin can switch it.
- **LSTM** forecasts each parameter's value at t + h from a 6-period window,
  pooled across stations with per-series scaling from training data, and early
  stopping on validation. Reported per parameter, in its own unit: MAE and RMSE
  against persistence and seasonal-naive baselines.
- **Alert quality.** False Alarm Rate (warnings not followed by an exceedance ÷
  warnings) and Missed Exceedance Rate (exceedances with no warning ÷
  exceedances) on the test period.

### Alert rules

- Exceedance alerts are raised only for readings from the last 90 days
  (adjustable in System Settings), so loading years of history does not flood
  the Alerts page. Older exceedances still appear in reports.
- Early warnings are raised only for periods that have not ended yet.
- Reminders: `serve.py` emails about alerts nobody opened within the time set in
  System Settings (24 hours by default). If you run the server another way,
  schedule `python manage.py send_alert_reminders` hourly.
- Email is written to `var/sent_emails/` until SMTP is set with `AMP_EMAIL_HOST`,
  `AMP_EMAIL_PORT`, `AMP_EMAIL_USER`, `AMP_EMAIL_PASSWORD` and `AMP_EMAIL_FROM`.

## Settings

Organisation details, test-copy mode, alert timing, the retraining suggestion
and sign-in lockout are changed in the app under **System Settings**.

Installation settings are environment variables: `AMP_DB_NAME` (amp_monitor),
`AMP_DB_USER` (root), `AMP_DB_PASSWORD`, `AMP_DB_HOST`, `AMP_DB_PORT`,
`AMP_HOST` (127.0.0.1), `AMP_PORT` (8000), `AMP_ALLOWED_HOSTS`,
`AMP_SECRET_KEY` (otherwise generated in `var/`), `AMP_DEBUG` (0; never 1 in
use), `AMP_HTTPS` (1 when served over HTTPS), `AMP_PERIOD` (M), `AMP_HORIZON`
(1), `AMP_LOOKBACK` (6), and the email settings above.

**MariaDB 10.4 note.** XAMPP ships MariaDB 10.4, while Django 5.2 officially
needs 10.5+. `amp/dbbackend` relaxes the version check and avoids
`INSERT … RETURNING`, which 10.4 lacks. Upgrade MariaDB when possible and set
`ENGINE` back to `django.db.backends.mysql`.

## Tests

```
.venv\Scripts\python manage.py test tests
```

Uses a separate `test_amp_monitor` database (or set `AMP_DB_ENGINE=sqlite` to
run without MySQL). The tests cover the label rule, next-period labels, that
features never use future readings, the ordered date split, each upload check,
the role access matrix, acknowledgment logging, the append-only audit log,
threshold, station and settings change logging, the alert look-back rule,
first-run setup and the sign-in lockout.
