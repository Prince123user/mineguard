from django.urls import path

from . import views

urlpatterns = [
    path("", views.predictions, name="predictions"),
    path("models/", views.model_management, name="model_management"),
    path("models/retrain/", views.retrain, name="model_retrain"),
    path("models/<int:pk>/activate/", views.activate, name="model_activate"),
]
