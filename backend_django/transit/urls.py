"""
UniRide CTMS v2.0 — Transit URL Configuration
Exposes routes under /api/v1/transit/
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .attendance_admin import roster, bulk_students, bulk_drivers
from .reports import export_report
from .operations import balance_allocations, evolve_schedule

router = DefaultRouter()
router.register("stops", views.StopViewSet, basename="stops")
router.register("routes", views.RouteViewSet, basename="routes")
router.register("buses", views.BusViewSet, basename="buses")
router.register("schedules", views.ScheduleViewSet, basename="schedules")
router.register("bookings", views.BookingViewSet, basename="bookings")
router.register("feedbacks", views.FeedbackViewSet, basename="feedbacks")
router.register("route-stops", views.RouteStopViewSet, basename="route-stops")
router.register("attendance", views.AttendanceViewSet, basename="attendance")
router.register("driver-attendance", views.DriverAttendanceViewSet, basename="driver-attendance")
router.register("waitlist", views.WaitlistViewSet, basename="waitlist")

urlpatterns = [
    path("attendance/roster/", roster),
    path("attendance/bulk/", bulk_students),
    path("driver-attendance/bulk/", bulk_drivers),
    path("allocations/balance/", balance_allocations, name="allocation-balance"),
    path("schedules/evolve/", evolve_schedule, name="schedule-evolve"),
    path("reports/export/", export_report, name="report-export"),
    path("pass/", views.boarding_pass, name="boarding-pass"),
    path("attendance/manual/", views.manual_attendance, name="attendance-manual"),
    path("driver-shift/", views.driver_shift, name="driver-shift"),
    # ─── Specialized Algorithmic Endpoints (MUST come before router) ───
    path("attendance/check-in/", views.verify_and_checkin_attendance, name="attendance-checkin"),
    path("seats/reserve/", views.reserve_seat_avl, name="seat-reserve"),
    path("nearest-stops/", views.nearest_stops_kdtree, name="stop-nearest"),
    path("stops/nearest/", views.nearest_stops_kdtree, name="stops-nearest-alias"),
    path("autocomplete-stops/", views.autocomplete_stops_trie, name="stop-autocomplete"),
    path("stops/autocomplete/", views.autocomplete_stops_trie, name="stops-autocomplete-alias"),
    path("optimize-route/", views.optimize_route_graph, name="route-optimize"),
    path("routes/optimize/", views.optimize_route_graph, name="routes-optimize-alias"),

    # ─── DRF Router (CRUD ViewSets) ───
    path("", include(router.urls)),
]
