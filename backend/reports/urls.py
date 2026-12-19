from django.urls import path

from .views import generate_report


urlpatterns = [
    path("reports/generate/", generate_report),
]
