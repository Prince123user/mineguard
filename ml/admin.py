from django.contrib import admin

from .models import ModelRun, Prediction

admin.site.register(ModelRun)
admin.site.register(Prediction)
