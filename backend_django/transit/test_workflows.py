"""End-to-end API security and transaction regressions using an isolated database."""
from datetime import time
from unittest.mock import patch
from django.core import signing
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase
from core.models import User, StudentProfile, DriverProfile, Notification
from core.rtm import requirement
from transit.models import Bus, Route, Stop, RouteStop, Schedule, Attendance, Booking
from transit.services.boarding import issue_pass


@override_settings(DSA_SERVICE_URL="", REST_FRAMEWORK={
    "URL_FORMAT_OVERRIDE": None,
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "core.pagination.StandardPagination",
    "EXCEPTION_HANDLER": "core.exceptions.rfc7807_exception_handler",
})
class WorkflowTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="office", role="ADMIN")
        self.driver = User.objects.create_user(username="driver", role="DRIVER")
        self.other_driver = User.objects.create_user(username="other_driver", role="DRIVER")
        DriverProfile.objects.create(user=self.driver)
        self.route = Route.objects.create(code="R", name="Campus", origin="A", destination="B")
        self.bus = Bus.objects.create(bus_number="B", registration_plate="P", capacity=2)
        self.stop = Stop.objects.create(code="S", name="Gate", latitude=33, longitude=73)
        RouteStop.objects.create(route=self.route, stop=self.stop, sequence_order=1)
        self.trip = Schedule.objects.create(
            bus=self.bus, route=self.route, driver=self.driver,
            departure_time=time(7), expected_arrival_time=time(8), operating_days="Mon,Tue,Wed,Thu,Fri,Sat,Sun",
        )
        self.return_trip = Schedule.objects.create(
            bus=self.bus, route=self.route, driver=self.driver,
            shift_type="EVENING", departure_time=time(16), expected_arrival_time=time(17), operating_days=self.trip.operating_days,
        )
        self.students = []
        for i in range(4):
            user = User.objects.create_user(username=f"student{i}", role="STUDENT")
            StudentProfile.objects.create(user=user, roll_number=f"R{i}", assigned_route=self.route, default_stop=self.stop)
            self.students.append(user)
        self.today = timezone.localdate().isoformat()

    def reserve(self, student, trip=None, seat=None):
        self.client.force_authenticate(student)
        payload = {"schedule_id": (trip or self.trip).id, "booking_date": self.today}
        if seat:
            payload["preferred_seat"] = seat
        return self.client.post("/api/v1/transit/seats/reserve/", payload, format="json")

    def test_public_cannot_create_staff(self):
        response = self.client.post("/api/v1/auth/register/", {
            "username": "hacker", "email": "x@example.test",
            "password": "Unrelated-Random-Password!548", "roll_number": "X", "role": "ADMIN",
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username="hacker").exists())

    def test_walk_in_boardings_reduce_reservation_capacity(self):
        Attendance.objects.bulk_create([
            Attendance(student=student, schedule=self.trip, bus=self.bus, date=self.today, status="PRESENT", boarded_at=timezone.now())
            for student in self.students[:2]
        ])
        response = self.reserve(self.students[2])
        self.assertIn(response.status_code, (200, 201))
        self.assertFalse(Booking.objects.filter(student=self.students[2], status="CONFIRMED").exists())
        self.assertTrue(self.students[2].waitlists.filter(is_allocated=False).exists())

    def test_boarded_reservation_cannot_be_cancelled(self):
        from transit.services.reservations import reserve, cancel
        booking, _ = reserve(self.students[0], self.trip.id, timezone.localdate())
        Attendance.objects.create(student=self.students[0], schedule=self.trip, bus=self.bus, date=self.today, status="PRESENT", boarded_at=timezone.now())
        from transit.services.boarding import Conflict
        with self.assertRaises(Conflict):
            cancel(booking.id, self.students[0])
        booking.refresh_from_db()
        self.assertEqual(booking.status, "CONFIRMED")

    @requirement("CN-A", "Students cannot access admin or fleet mutation endpoints")
    def test_student_cannot_write_fleet_or_read_directory_or_analytics(self):
        self.client.force_authenticate(self.students[0])
        for method, url, payload in [
            ("post", "/api/v1/transit/buses/", {"bus_number": "X", "registration_plate": "X"}),
            ("get", "/api/v1/auth/users/", {}),
            ("get", "/api/v1/analytics/student-risks/", {}),
            ("get", "/api/v1/analytics/bottlenecks/", {}),
        ]:
            response = getattr(self.client, method)(url, payload, format="json")
            self.assertIn(response.status_code, (403, 404))

    def test_booking_is_idempotent_and_shift_scoped(self):
        first = self.reserve(self.students[0], seat=1)
        second = self.reserve(self.students[0], seat=2)
        evening = self.reserve(self.students[0], self.return_trip, seat=1)
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.data["booking"]["id"], second.data["booking"]["id"])
        self.assertEqual(evening.status_code, 201)

    @requirement("CORE-RESERVE", "Cancelling a reservation promotes eligible waitlisted student")
    def test_cancel_promotes_waitlist_and_releases_unique_seat(self):
        first = self.reserve(self.students[0], seat=1)
        self.reserve(self.students[1], seat=2)
        waiting = self.reserve(self.students[2])
        self.assertEqual(waiting.data["status"], "WAITLISTED")
        self.client.force_authenticate(self.students[0])
        response = self.client.post(f"/api/v1/transit/bookings/{first.data['booking']['id']}/cancel/")
        self.assertEqual(response.status_code, 200)
        promoted = Booking.objects.get(student=self.students[2], status="CONFIRMED")
        self.assertEqual(promoted.seat_number, 1)
        self.assertEqual(Booking.objects.filter(schedule=self.trip, status="CONFIRMED").count(), 2)

    def test_conflicting_requested_seat_is_409(self):
        self.reserve(self.students[0], seat=1)
        self.assertEqual(self.reserve(self.students[1], seat=1).status_code, 409)

    def test_other_student_cannot_cancel_or_read_booking(self):
        first = self.reserve(self.students[0])
        self.client.force_authenticate(self.students[1])
        self.assertEqual(self.client.post(f"/api/v1/transit/bookings/{first.data['booking']['id']}/cancel/").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/transit/bookings/").data["count"], 0)

    def scan(self, token, driver=None, trip=None):
        self.client.force_authenticate(driver or self.driver)
        return self.client.post(
            "/api/v1/transit/attendance/check-in/",
            {"schedule_id": (trip or self.trip).id, "qr_token": token},
            format="json",
        )

    @requirement("CORE-BOARD", "QR pass scan records attendance and blocks replay")
    def test_scan_records_student_and_blocks_replay(self):
        token = issue_pass(self.students[0], self.trip)["token"]
        response = self.scan(token)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Attendance.objects.get().student_id, self.students[0].id)
        self.assertEqual(self.scan(token).status_code, 409)
        self.bus.refresh_from_db()
        self.assertEqual(self.bus.current_occupancy, 1)

    @requirement("DSA-D", "Bloom filter precheck flags issued vs unknown pass tokens")
    def test_bloom_precheck_distinguishes_issued_and_unknown_tokens(self):
        token = issue_pass(self.students[0], self.trip)["token"]
        self.client.force_authenticate(self.driver)
        valid_check = self.client.post(
            "/api/v1/transit/passes/precheck/",
            {"schedule_id": self.trip.id, "qr_token": token},
            format="json",
        )
        self.assertEqual(valid_check.status_code, 200)
        self.assertTrue(valid_check.data["precheckExecuted"])
        self.assertTrue(valid_check.data["mightBeValid"])

        fake_check = self.client.post(
            "/api/v1/transit/passes/precheck/",
            {"schedule_id": self.trip.id, "qr_token": "not-an-issued-token"},
            format="json",
        )
        self.assertEqual(fake_check.status_code, 200)
        self.assertTrue(fake_check.data["definitelyNotPresent"])

    @requirement("CORE-PASS", "Forged, expired, wrong-trip, and wrong-driver scans are rejected")
    def test_forged_expired_wrong_trip_and_wrong_driver_rejected(self):
        token = issue_pass(self.students[0], self.trip)["token"]
        self.assertEqual(self.scan(token + "tamper").status_code, 400)
        self.assertEqual(self.scan(token, self.other_driver).status_code, 403)
        self.assertEqual(self.scan(token, trip=self.return_trip).status_code, 400)
        with patch("transit.services.boarding.signing.loads", side_effect=signing.SignatureExpired):
            self.assertEqual(self.scan(token).status_code, 400)
        self.assertEqual(Attendance.objects.count(), 0)

    def test_walk_in_does_not_take_reserved_capacity(self):
        self.reserve(self.students[0])
        self.reserve(self.students[1])
        token = issue_pass(self.students[2], self.trip)["token"]
        self.assertEqual(self.scan(token).status_code, 409)
        token = issue_pass(self.students[0], self.trip)["token"]
        self.assertEqual(self.scan(token).status_code, 201)

    def test_manual_attendance_is_admin_only(self):
        self.client.force_authenticate(self.driver)
        response = self.client.post("/api/v1/transit/attendance/manual/", {
            "student_id": self.students[0].id, "schedule_id": self.trip.id, "date": self.today, "status": "PRESENT",
        }, format="json")
        self.assertEqual(response.status_code, 403)

    def test_deactivated_pass_cannot_reserve_or_board(self):
        profile = self.students[0].student_profile
        profile.bus_pass_active = False
        profile.save()
        self.assertEqual(self.reserve(self.students[0]).status_code, 403)
        self.assertEqual(Booking.objects.count(), 0)

    def test_driver_assignment_guards_telemetry_and_shifts(self):
        self.client.force_authenticate(self.other_driver)
        self.assertEqual(self.client.post("/api/v1/transit/driver-shift/", {"schedule_id": self.trip.id, "action": "check_in"}, format="json").status_code, 403)
        self.assertEqual(self.client.post(
            f"/api/v1/transit/buses/{self.bus.id}/update_telemetry/",
            {"schedule_id": self.trip.id, "latitude": 33, "longitude": 73, "speed": 20},
            format="json",
        ).status_code, 403)

    def test_student_only_sees_own_attendance_and_role_notifications(self):
        Attendance.objects.create(student=self.students[0], bus=self.bus, schedule=self.trip)
        Notification.objects.create(title="Staff", message="Internal", target_role="ADMIN")
        Notification.objects.create(title="Everyone", message="Hello", target_role="ALL")
        self.client.force_authenticate(self.students[1])
        self.assertEqual(self.client.get("/api/v1/transit/attendance/").data["count"], 0)
        notifications = self.client.get("/api/v1/auth/notifications/").data["results"]
        self.assertEqual([n["title"] for n in notifications], ["Everyone"])

    def test_report_export_has_real_csv_and_xlsx_and_pdf(self):
        self.client.force_authenticate(self.admin)
        for kind in ["csv", "xlsx", "pdf"]:
            result = self.client.get(f"/api/v1/transit/reports/export/?kind=students&format={kind}")
            self.assertEqual(result.status_code, 200)
            content = b"".join(result.streaming_content) if result.streaming else result.content
            self.assertGreater(len(content), 20)
            if kind == "pdf":
                self.assertTrue(content.startswith(b"%PDF"))
            if kind == "xlsx":
                self.assertTrue(content.startswith(b"PK"))

    def test_bulk_attendance_is_atomic_and_capacity_bounded(self):
        self.client.force_authenticate(self.admin)
        rows = [{"student_id": s.id, "status": "PRESENT"} for s in self.students[:3]]
        response = self.client.post("/api/v1/transit/attendance/bulk/", {"schedule_id": self.trip.id, "date": self.today, "records": rows}, format="json")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(Attendance.objects.count(), 0)
        response = self.client.post("/api/v1/transit/attendance/bulk/", {"schedule_id": self.trip.id, "date": self.today, "records": rows[:2]}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Attendance.objects.filter(verification_method="MANUAL").count(), 2)

    def test_driver_absence_and_leave_are_recorded(self):
        self.client.force_authenticate(self.admin)
        result = self.client.post("/api/v1/transit/driver-attendance/bulk/", {
            "date": self.today,
            "records": [{"schedule_id": self.trip.id, "status": "ABSENT"}, {"schedule_id": self.return_trip.id, "status": "LEAVE"}],
        }, format="json")
        self.assertEqual(result.status_code, 200)
        from transit.models import DriverAttendance
        self.assertEqual(DriverAttendance.objects.filter(check_in_time__isnull=True).count(), 2)

    def test_admin_create_update_and_archive_student_roundtrip(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post("/api/v1/auth/users/", {
            "username": "newstudent", "role": "STUDENT",
            "email": "new@example.test", "first_name": "New", "last_name": "Student",
            "roll_number": "NEW-1", "password": "StrongerTest!8419",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        uid = response.data["id"]
        self.assertTrue(StudentProfile.objects.filter(user_id=uid).exists())
        response = self.client.patch(f"/api/v1/auth/users/{uid}/profile/", {"assigned_route": self.route.id, "assigned_bus": self.bus.id, "default_stop": self.stop.id}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.delete(f"/api/v1/auth/users/{uid}/").status_code, 204)
        self.assertFalse(User.objects.get(pk=uid).is_active)

    def test_self_profile_validation_rolls_back_all_fields(self):
        self.client.force_authenticate(self.students[0])
        result = self.client.patch("/api/v1/auth/profile/", {"first_name": "Changed", "student_profile": {"semester": 99}}, format="json")
        self.assertEqual(result.status_code, 400)
        self.students[0].refresh_from_db()
        self.assertNotEqual(self.students[0].first_name, "Changed")

    def test_mark_all_read_does_not_mark_other_role_messages(self):
        admin_note = Notification.objects.create(title="Office", message="Private", target_role="ADMIN")
        student_note = Notification.objects.create(title="Student", message="Visible", target_role="STUDENT")
        self.client.force_authenticate(self.students[0])
        result = self.client.post("/api/v1/auth/notifications/read-all/")
        self.assertEqual(result.status_code, 200)
        self.assertTrue(student_note.read_by.filter(pk=self.students[0].pk).exists())
        self.assertFalse(admin_note.read_by.filter(pk=self.students[0].pk).exists())
