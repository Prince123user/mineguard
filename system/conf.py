"""One place to read system settings: deployment settings plus the values
an administrator edits on the System Settings page."""
from django.conf import settings
from django.db.utils import DatabaseError


def amp():
    values = dict(settings.AMP)
    try:
        from .models import Configuration

        c = Configuration.load()
    except DatabaseError:  # before the first migration
        return values
    values.update(
        COMPANY=c.company,
        SITE_NAME=c.site_name,
        LOCATION=c.location,
        TEST_COPY=c.test_copy,
        ALERT_LOOKBACK_DAYS=c.alert_lookback_days,
        ALERT_REMINDER_HOURS=c.alert_reminder_hours,
        RETRAIN_MIN_NEW_RECORDS=c.retrain_min_new_records,
        LOGIN_MAX_ATTEMPTS=c.login_max_attempts,
        LOGIN_LOCKOUT_MINUTES=c.login_lockout_minutes,
    )
    return values
