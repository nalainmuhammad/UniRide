"""
UniRide CTMS v2.0 — Telemetry URL Configuration
Exposes routes under /api/v1/telemetry/
"""

from django.urls import path
from . import views

urlpatterns = [
    path("live-fleet/", views.live_fleet_telemetry_view, name="telemetry-live-fleet"),
]
