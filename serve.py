"""Run the AMP Compliance Risk Monitor with a production web server.

    .venv\Scripts\python serve.py

Serves on http://127.0.0.1:8000 (set AMP_HOST=0.0.0.0 to allow other computers
on the network, and add their address to AMP_ALLOWED_HOSTS). Also sends alert
reminders every 15 minutes, so no separate scheduled task is needed.
"""
import logging
import os
import threading
import time

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "amp.settings")

import django  # noqa: E402

django.setup()

from django.core.management import call_command  # noqa: E402
from django.db import close_old_connections  # noqa: E402
from waitress import serve  # noqa: E402

from amp.wsgi import application  # noqa: E402

log = logging.getLogger("amp")


def reminder_loop(every=15 * 60):
    from alerts.services import send_reminders

    while True:
        time.sleep(every)
        try:
            close_old_connections()
            due = send_reminders()
            if due:
                log.info("Sent reminders for %d alert(s)", len(due))
        except Exception:
            log.exception("Reminder job failed")
        finally:
            close_old_connections()


if __name__ == "__main__":
    call_command("migrate", interactive=False, verbosity=0)  # apply any pending database changes
    host, port = os.environ.get("AMP_HOST", "127.0.0.1"), int(os.environ.get("AMP_PORT", "8000"))
    threading.Thread(target=reminder_loop, daemon=True).start()
    log.info("AMP Compliance Risk Monitor on http://%s:%s", "localhost" if host == "127.0.0.1" else host, port)
    serve(application, host=host, port=port, threads=8)
