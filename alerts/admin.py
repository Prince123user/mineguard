from django.contrib import admin

from .models import Alert


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ["created_at", "kind", "station", "parameter", "reference_date", "acknowledged_at"]
    list_filter = ["kind", "station"]
