from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("upload/", views.upload, name="upload"),
    path("upload/manual/", views.manual_entry, name="manual_entry"),
    path("upload/history/", views.upload_history, name="upload_history"),
    path("upload/template.csv", views.upload_template, name="upload_template"),
    path("upload/<int:pk>/", views.upload_review, name="upload_review"),
    path("upload/<int:pk>/store/", views.upload_store, name="upload_store"),
    path("upload/<int:pk>/discard/", views.upload_discard, name="upload_discard"),
    path("thresholds/", views.thresholds, name="thresholds"),
    path("thresholds/new/", views.parameter_create, name="parameter_create"),
    path("thresholds/<slug:key>/", views.threshold_edit, name="threshold_edit"),
    path("stations/", views.stations, name="stations"),
    path("stations/new/", views.station_edit, name="station_create"),
    path("stations/<int:pk>/", views.station_edit, name="station_edit"),
]
