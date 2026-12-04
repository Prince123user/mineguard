from django.contrib import admin

from .models import Parameter, Reading, Station, UploadBatch


@admin.register(Station)
class StationAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "medium", "is_active"]
    filter_horizontal = ["parameters"]


@admin.register(Parameter)
class ParameterAdmin(admin.ModelAdmin):
    list_display = ["key", "name", "unit", "medium", "lower_limit", "upper_limit", "verified"]


@admin.register(Reading)
class ReadingAdmin(admin.ModelAdmin):
    list_display = ["sampled_on", "station", "parameter", "value"]
    list_filter = ["station", "parameter"]


admin.site.register(UploadBatch)
admin.site.site_header = "AMP Compliance Risk Monitor — data administration"
