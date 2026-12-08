"""
UniRide CTMS v2.0 — IDS Analytics URL Configuration
Exposes routes under /api/v1/analytics/
"""

from django.urls import path
from . import views

urlpatterns = [
    path("student-risks/", views.student_risk_view, name="analytics-student-risks"),
    path("demand-forecast/", views.demand_forecast_view, name="analytics-demand-forecast"),
    path("bottlenecks/", views.bottlenecks_view, name="analytics-bottlenecks"),
    path("sentiment/", views.sentiment_analysis_view, name="analytics-sentiment"),
    path("dashboard-summary/", views.dashboard_summary_view, name="analytics-dashboard-summary"),
]
