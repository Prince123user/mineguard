from django.core.management.base import BaseCommand

from alerts.services import send_reminders


class Command(BaseCommand):
    help = "Email a reminder for alerts nobody has opened within AMP_ALERT_REMINDER_HOURS. Schedule hourly."

    def handle(self, *args, **opts):
        due = send_reminders()
        self.stdout.write(f"Reminders sent for {len(due)} alert(s).")
