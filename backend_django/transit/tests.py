"""
UniRide CTMS v2.0 — Transit App Unit Tests
Validates transit models, fleet ViewSets, seat reservation logic,
attendance check-in, and algorithmic endpoint integration.
"""

from datetime import date, time
from core.models import StudentProfile
from core.rtm import requirement
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient, APITestCase
from rest_framework import status

from .models import Bus, Route, Stop, RouteStop, Schedule, Booking, Feedback

User = get_user_model()


class BusModelTests(TestCase):
    """Validates Bus model and computed properties."""

    def test_create_bus(self):
        bus = Bus.objects.create(
            bus_number="TEST-01", registration_plate="TST-001",
            capacity=50, current_occupancy=30
        )
        self.assertEqual(bus.available_seats, 20)
        self.assertEqual(bus.status, Bus.Status.INACTIVE)
        self.assertIn("TEST-01", str(bus))

    def test_available_seats_at_capacity(self):
        bus = Bus.objects.create(
            bus_number="FULL-01", registration_plate="FUL-001",
            capacity=50, current_occupancy=50
        )
        self.assertEqual(bus.available_seats, 0)

    def test_available_seats_over_capacity(self):
        bus = Bus.objects.create(
            bus_number="OVER-01", registration_plate="OVR-001",
            capacity=50, current_occupancy=55
        )
        self.assertEqual(bus.available_seats, 0)  # max(0, -5) = 0


class StopModelTests(TestCase):
    """Validates Stop model."""

    def test_create_stop(self):
        stop = Stop.objects.create(
            name="Test Stop", code="TS-01",
            latitude=33.6844, longitude=73.0479
        )
        self.assertTrue(stop.is_active)
        self.assertIn("TS-01", str(stop))


class RouteModelTests(TestCase):
    """Validates Route model with RouteStop ordering."""

    def test_create_route_with_stops(self):
        route = Route.objects.create(
            name="Test Route", code="TR-01",
            origin="Start", destination="End",
            total_distance_km=10.5, estimated_duration_min=25
        )
        stop1 = Stop.objects.create(name="First", code="F1", latitude=33.60, longitude=73.00)
        stop2 = Stop.objects.create(name="Last", code="L1", latitude=33.65, longitude=73.01)

        RouteStop.objects.create(route=route, stop=stop1, sequence_order=1, distance_from_start_km=0.0)
        RouteStop.objects.create(route=route, stop=stop2, sequence_order=2, distance_from_start_km=10.5)

        self.assertEqual(route.route_stops.count(), 2)
        first_rs = route.route_stops.first()
        self.assertEqual(first_rs.sequence_order, 1)


class BookingModelTests(TestCase):
    """Validates seat booking unique constraints."""

    def setUp(self):
        self.student = User.objects.create_user(username="book_student", password="TestPass123", role=User.Role.STUDENT)
        self.bus = Bus.objects.create(bus_number="BK-01", registration_plate="BK-001", capacity=50)
        self.route = Route.objects.create(name="Booking Route", code="BR-01", origin="A", destination="B")
        driver = User.objects.create_user(username="booking_driver", role="DRIVER")
        self.schedule = Schedule.objects.create(bus=self.bus, route=self.route, driver=driver,
            departure_time=time(7), expected_arrival_time=time(8), operating_days="Mon,Tue,Wed,Thu,Fri,Sat,Sun")

    def test_create_booking(self):
        booking = Booking.objects.create(
            student=self.student, bus=self.bus, route=self.route, schedule=self.schedule,
            seat_number=5, booking_date=date.today()
        )
        self.assertEqual(booking.status, Booking.Status.CONFIRMED)
        self.assertIn("Seat 5", str(booking))

    def test_duplicate_seat_blocked(self):
        Booking.objects.create(
            student=self.student, bus=self.bus, route=self.route, schedule=self.schedule,
            seat_number=10, booking_date=date.today()
        )
        student2 = User.objects.create_user(username="book_student2", password="TestPass123", role=User.Role.STUDENT)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Booking.objects.create(
                student=student2, bus=self.bus, route=self.route, schedule=self.schedule,
                seat_number=10, booking_date=date.today()
            )


class FeedbackModelTests(TestCase):
    """Validates Feedback with NLP sentiment fields."""

    def test_create_feedback_with_sentiment(self):
        student = User.objects.create_user(username="fb_student", password="TestPass123", role=User.Role.STUDENT)
        bus = Bus.objects.create(bus_number="FB-01", registration_plate="FB-001", capacity=50)
        fb = Feedback.objects.create(
            student=student, bus=bus, rating=4,
            category=Feedback.Category.PUNCTUALITY,
            comment="Very good timing today",
            sentiment_score=0.72, sentiment_label="POSITIVE"
        )
        self.assertEqual(fb.sentiment_label, "POSITIVE")
        self.assertIn("POSITIVE", str(fb))
        self.assertIn("4★", str(fb))


@override_settings(
    DSA_SERVICE_URL="",
    CHANNEL_LAYERS={"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}},
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
)
class TransitAPITests(APITestCase):
    """Integration tests for transit REST API endpoints."""

    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_superuser(
            username="api_admin", password="Admin@123", role=User.Role.ADMIN
        )
        self.student = User.objects.create_user(
            username="api_student", password="Student@123",
            first_name="API", last_name="Student", role=User.Role.STUDENT
        )
        self.bus = Bus.objects.create(
            bus_number="API-01", registration_plate="API-001",
            capacity=50, current_occupancy=10, status=Bus.Status.EN_ROUTE
        )
        self.route = Route.objects.create(
            name="API Route", code="AR-01",
            origin="Start", destination="End"
        )
        self.stop = Stop.objects.create(
            name="API Stop", code="AS-01",
            latitude=33.68, longitude=73.05
        )
        driver = User.objects.create_user(username="api_driver", role="DRIVER")
        self.schedule = Schedule.objects.create(bus=self.bus, route=self.route, driver=driver,
            departure_time=time(7), expected_arrival_time=time(8), operating_days="Mon,Tue,Wed,Thu,Fri,Sat,Sun")
        StudentProfile.objects.create(user=self.student, roll_number="API-001", assigned_route=self.route)


    def test_list_buses(self):
        response = self.client.get("/api/v1/transit/buses/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_list_routes(self):
        response = self.client.get("/api/v1/transit/routes/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_list_stops(self):
        response = self.client.get("/api/v1/transit/stops/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_seat_reservation_endpoint(self):
        self.client.force_authenticate(user=self.student)
        data = {
            "schedule_id": self.schedule.id,
            "booking_date": str(date.today()),
        }
        response = self.client.post("/api/v1/transit/seats/reserve/", data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "CONFIRMED")
        self.assertIn("seat_number", response.data["booking"])

    def test_seat_reservation_waitlist_full_bus(self):
        self.bus.current_occupancy = 50
        self.bus.save()
        # Fill all seats
        for i in range(1, 51):
            User.objects.create_user(username=f"fill_{i}", role=User.Role.STUDENT)
        for i in range(1, 51):
            user = User.objects.get(username=f"fill_{i}")
            Booking.objects.create(
                student=user, bus=self.bus, route=self.route, schedule=self.schedule,
                seat_number=i, booking_date=date.today()
            )

        self.client.force_authenticate(user=self.student)
        data = {
            "schedule_id": self.schedule.id,
            "booking_date": str(date.today()),
        }
        response = self.client.post("/api/v1/transit/seats/reserve/", data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "WAITLISTED")

    def test_feedback_submission_with_sentiment(self):
        self.client.force_authenticate(user=self.student)
        data = {
            "bus": self.bus.id,
            "route": self.route.id,
            "rating": 5,
            "category": "PUNCTUALITY",
            "comment": "Great and excellent on time service!",
        }
        response = self.client.post("/api/v1/transit/feedbacks/", data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["sentiment_label"], "POSITIVE")

    @requirement("DSA-B", "Nearest-stop matching endpoint returns ordered stops")
    def test_nearest_stops_endpoint(self):
        response = self.client.get("/api/v1/transit/nearest-stops/?lat=33.68&lng=73.05&k=2")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("nearestStops", response.data)

    @requirement("DSA-C", "Stop autocomplete endpoint suggests matching stop names")
    def test_autocomplete_stops_endpoint(self):
        response = self.client.get("/api/v1/transit/autocomplete-stops/?q=API")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("API Stop", response.data["suggestions"])

    @requirement("DSA-A", "Route optimization compares Dijkstra and A* across normal, busy, and closed-road scenarios")
    def test_optimize_route_scenarios_and_comparison(self):
        stop2 = Stop.objects.create(name="API Mid", code="AS-02", latitude=33.69, longitude=73.06)
        stop3 = Stop.objects.create(name="API End", code="AS-03", latitude=33.70, longitude=73.07)
        RouteStop.objects.create(route=self.route, stop=self.stop, sequence_order=1, distance_from_start_km=0)
        RouteStop.objects.create(route=self.route, stop=stop2, sequence_order=2, distance_from_start_km=1.5)
        RouteStop.objects.create(route=self.route, stop=stop3, sequence_order=3, distance_from_start_km=3.0)

        normal = self.client.post("/api/v1/transit/routes/optimize/", {
            "start_stop_id": self.stop.id,
            "goal_stop_id": stop3.id,
            "scenario": "normal",
        }, format="json")
        self.assertEqual(normal.status_code, status.HTTP_200_OK)
        self.assertEqual(normal.data["path"], [self.stop.id, stop2.id, stop3.id])
        self.assertIn("comparison", normal.data)
        self.assertIn("dijkstra", normal.data["comparison"])
        self.assertIn("astar", normal.data["comparison"])

        closed = self.client.post("/api/v1/transit/routes/optimize/", {
            "start_stop_id": self.stop.id,
            "goal_stop_id": stop3.id,
            "scenario": "closed_road",
            "closed_stop_id": stop2.id,
        }, format="json")
        self.assertEqual(closed.status_code, status.HTTP_200_OK)
        self.assertFalse(closed.data["found"])

    @requirement("CN-B", "Public routes/stops allow edge caching while private records disable caching")
    def test_edge_cache_control_headers(self):
        public_routes = self.client.get("/api/v1/transit/routes/")
        public_stops = self.client.get("/api/v1/transit/stops/")
        self.assertIn("public", public_routes["Cache-Control"])
        self.assertIn("public", public_stops["Cache-Control"])

        self.client.force_authenticate(user=self.student)
        private_bookings = self.client.get("/api/v1/transit/bookings/")
        private_attendance = self.client.get("/api/v1/transit/attendance/")
        self.assertIn("no-store", private_bookings["Cache-Control"])
        self.assertIn("no-store", private_attendance["Cache-Control"])

    @requirement("CN-POLL", "Public live fleet polling returns vehicle coordinates without caching")
    def test_live_fleet_polling_endpoint(self):
        response = self.client.get("/api/v1/telemetry/live-fleet/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("buses", response.data)
        self.assertEqual(response["Cache-Control"], "no-store")


@override_settings(DSA_SERVICE_URL="")
class UETRouteDataAndRoutingTests(APITestCase):
    """Verifies exact UET Lahore source preservation, repeated stops, and interval-based routing."""

    @classmethod
    def setUpTestData(cls):
        from transit.services.uet_catalog import import_uet_catalog
        cls.routes, _ = import_uet_catalog()

    def test_exact_22_routes_imported_without_route_2a_and_preserving_quirks(self):
        codes = set(Route.objects.values_list("code", flat=True))
        self.assertEqual(len(codes), 22)
        self.assertNotIn("Route-2A", codes)
        self.assertIn("Route-2", codes)

        r1 = Route.objects.get(code="Route-1")
        self.assertEqual(r1.morning_total_duration_raw, "0:32")
        self.assertEqual(r1.afternoon_total_duration_raw, "")

        # Repeated stops preserved as separate RouteStop occurrences
        r3_m_names = list(
            RouteStop.objects.filter(route__code="Route-3", shift_direction="MORNING")
            .order_by("sequence_order")
            .values_list("raw_stop_name", flat=True)
        )
        self.assertEqual(r3_m_names.count("Defence Mor"), 2)

        r12_m_names = list(
            RouteStop.objects.filter(route__code="Route-12", shift_direction="MORNING")
            .order_by("sequence_order")
            .values_list("raw_stop_name", flat=True)
        )
        self.assertEqual(r12_m_names[2:4], ["Expo Center", "Expo Center"])

        # Blank labels, '0', and Urdu labels preserved verbatim
        self.assertTrue(Stop.objects.filter(name="").exists())
        self.assertTrue(Stop.objects.filter(name="0").exists())
        self.assertTrue(Stop.objects.filter(name="Qainchi قینچی").exists())
        self.assertTrue(Stop.objects.filter(name="Mughal Pura  Chowk").exists())
        self.assertTrue(Stop.objects.filter(name="Bouble road").exists())

        # Unapproved coordinates remain NULL
        self.assertFalse(Stop.objects.filter(latitude__isnull=False).exists())

    def test_uet_interval_routing_uses_dijkstra_when_coordinates_null(self):
        r1 = Route.objects.get(code="Route-1")
        m_stops = list(r1.route_stops.filter(shift_direction="MORNING").order_by("sequence_order"))
        start_stop = m_stops[0].stop  # Ring Road
        end_stop = m_stops[-1].stop   # UET
        mid_stop = m_stops[4].stop    # Joray Pul

        res = self.client.post("/api/v1/transit/routes/optimize/", {
            "start_stop_id": start_stop.id,
            "goal_stop_id": end_stop.id,
            "scenario": "normal",
            "shift": "MORNING",
        }, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data["found"])
        self.assertEqual(res.data["weightUnit"], "minutes")
        self.assertFalse(res.data["astarAvailable"])
        self.assertIsNone(res.data["totalDistanceKm"])
        self.assertEqual(res.data["estimatedMinutes"], 50.0)
        self.assertEqual(res.data["path"][0], start_stop.id)
        self.assertEqual(res.data["path"][-1], end_stop.id)

        closed = self.client.post("/api/v1/transit/routes/optimize/", {
            "start_stop_id": start_stop.id,
            "goal_stop_id": end_stop.id,
            "scenario": "closed_road",
            "shift": "MORNING",
            "closed_stop_id": mid_stop.id,
        }, format="json")
        self.assertEqual(closed.status_code, status.HTTP_200_OK)
        self.assertFalse(closed.data["found"])

    def test_nearest_stops_skips_null_coordinates_safely(self):
        res = self.client.get("/api/v1/transit/nearest-stops/?lat=31.57993&lng=74.35610&k=3")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["stopCount"], 0)
        self.assertEqual(res.data["status"], "UNAVAILABLE_NO_COORDINATES")

    def test_autocomplete_preserves_urdu_and_english_names(self):
        res = self.client.get("/api/v1/transit/autocomplete-stops/?q=Qainchi")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("Qainchi قینچی", res.data["suggestions"])
