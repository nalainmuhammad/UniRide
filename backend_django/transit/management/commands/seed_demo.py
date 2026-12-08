"""Reproducible synthetic UET Lahore cohort data grounded in confirmed UET routes (excluding Route-2A)."""
import calendar
import csv
import hashlib
import json
import math
import os
import random
import secrets
from datetime import date, datetime, time, timedelta
from pathlib import Path
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from core.models import User, StudentProfile, DriverProfile, Notification
from transit.models import Bus, Stop, Route, RouteStop, Schedule, Attendance, Feedback, DriverAttendance, GpsTelemetryLog, ServiceDay
from transit.services.uet_catalog import clear_old_routes_and_synthetic_data, import_uet_catalog
from ids_analytics.sentiment_engine import nlp_engine


class Command(BaseCommand):
    help = "Generate >=3,000 synthetic students on the confirmed UET Lahore route catalogue and export CSVs."

    def add_arguments(self, parser):
        parser.add_argument("--students", type=int, default=3000)
        parser.add_argument("--month", default="2026-09")
        parser.add_argument("--seed", type=int, default=42)
        parser.add_argument("--reset", action="store_true", help="Replace existing routes/synthetic cohort cleanly before seeding.")
        parser.add_argument("--output", default=str(settings.BASE_DIR.parent / "data" / "synthetic"))

    def handle(self, *args, **options):
        try:
            first = date.fromisoformat(options["month"] + "-01")
        except ValueError:
            raise CommandError("Month must be YYYY-MM.")
        count = options["students"]
        if count < 3000 or count > 30000:
            raise CommandError("Student count must be between 3,000 and 30,000.")
        last = first.replace(day=calendar.monthrange(first.year, first.month)[1])
        if last >= timezone.localdate():
            raise CommandError("Use a completed calendar month.")
        rng = random.Random(options["seed"])
        output = Path(options["output"])
        output.mkdir(parents=True, exist_ok=True)

        if options["reset"]:
            clear_old_routes_and_synthetic_data()

        if StudentProfile.objects.filter(is_synthetic=True).count():
            actual = StudentProfile.objects.filter(is_synthetic=True).count()
            if actual != count or not Attendance.objects.filter(is_synthetic=True, date__range=(first, last)).exists():
                raise CommandError("A different synthetic dataset already exists. Pass --reset or use a separate database.")
            self.stdout.write("Existing UET synthetic dataset found; exporting without duplicating records.")
        else:
            with transaction.atomic():
                if not Route.objects.exists():
                    import_uet_catalog()
                self.generate(count, first, last, rng)
        self.export(output, first, last, options["seed"])
        self.stdout.write(self.style.SUCCESS(f"Dataset verified and exported to {output}"))

    def generate(self, count, first, last, rng):
        password = os.environ.get("DEMO_PASSWORD") or secrets.token_urlsafe(18)
        password_hash = make_password(password)
        admin, _ = User.objects.get_or_create(
            username="demo.admin",
            defaults={
                "email": "admin@example.test",
                "first_name": "Demo",
                "last_name": "Administrator",
                "role": "ADMIN",
                "is_staff": True,
                "is_superuser": True,
                "password": password_hash,
            },
        )

        routes = list(Route.objects.filter(is_active=True).exclude(code="Route-2A").order_by("sort_order", "id"))
        if len(routes) != 22:
            raise CommandError(f"Expected 22 verified UET Lahore routes, found {len(routes)}. Run import_uet_routes first.")

        # Precompute morning boarding stops (excluding UET destination and blank rows) and boundary times per route
        route_pickup_stops = {}
        route_shift_bounds = {}
        for route in routes:
            m_stops = list(route.route_stops.filter(shift_direction="MORNING").select_related("stop").order_by("sequence_order"))
            a_stops = list(route.route_stops.filter(shift_direction="AFTERNOON").select_related("stop").order_by("sequence_order"))
            eligible = [rs.stop for rs in m_stops if rs.stop.name not in ("", "UET")]
            if not eligible:
                eligible = [rs.stop for rs in m_stops if not rs.stop.is_blank_label]
            route_pickup_stops[route.id] = eligible
            route_shift_bounds[route.id] = {
                "MORNING": (
                    m_stops[0].scheduled_time if m_stops else None,
                    m_stops[-1].scheduled_time if m_stops else None,
                    m_stops[0].scheduled_time_raw if m_stops else "",
                    m_stops[-1].scheduled_time_raw if m_stops else "",
                    route.morning_total_duration_raw,
                ),
                "AFTERNOON": (
                    a_stops[0].scheduled_time if a_stops else None,
                    a_stops[-1].scheduled_time if a_stops else None,
                    a_stops[0].scheduled_time_raw if a_stops else "",
                    a_stops[-1].scheduled_time_raw if a_stops else "",
                    route.afternoon_total_duration_raw,
                ),
            }

        bus_count = math.ceil(count / 50)
        buses, drivers, schedules = [], [], []
        for i in range(bus_count):
            route = routes[i % len(routes)]
            bus = Bus.objects.create(
                bus_number=f"BUS-{i + 1:03}",
                registration_plate=f"SYN-LHR-{i + 1:04}",
                capacity=50,
                status="INACTIVE",
                model_name="Synthetic 50-seat UET demonstration coach",
                current_latitude=None,
                current_longitude=None,
            )
            driver = User.objects.create(
                username=f"demo.driver{i + 1:03}",
                email=f"driver{i + 1:03}@example.test",
                role="DRIVER",
                first_name="Demo Driver",
                last_name=f"{i + 1:03}",
                password=password_hash if i == 0 else "!",
                phone=f"+000200{i + 1:06}",
            )
            DriverProfile.objects.create(
                user=driver,
                license_number=f"SYN-LICENSE-{i + 1:04}",
                assigned_bus=bus,
                experience_years=3 + i % 15,
            )
            pair = []
            for shift in ("MORNING", "AFTERNOON"):
                dep, arr, dep_raw, arr_raw, tot_raw = route_shift_bounds[route.id][shift]
                pair.append(
                    Schedule.objects.create(
                        bus=bus,
                        driver=driver,
                        route=route,
                        shift_type=shift,
                        departure_time=dep,
                        expected_arrival_time=arr,
                        departure_time_raw=dep_raw,
                        expected_arrival_time_raw=arr_raw,
                        total_duration_raw=tot_raw,
                    )
                )
            buses.append(bus)
            drivers.append(driver)
            schedules.append(pair)

        first_names = ["Ayesha", "Bilal", "Hamza", "Fatima", "Ali", "Zainab", "Hassan", "Maryam", "Usman", "Hira", "Ahmed", "Sana", "Daniyal", "Noor", "Omar", "Iqra"]
        last_names = ["Khan", "Malik", "Ahmed", "Tariq", "Raza", "Iqbal", "Shah", "Siddiqui", "Butt", "Akhtar", "Qureshi", "Javed"]
        departments = ["Computer Science", "Data Science", "Electrical Engineering", "Mechanical Engineering", "Civil Engineering", "Architecture"]
        students = User.objects.bulk_create(
            [
                User(
                    username=f"demo.student{i + 1:04}",
                    email=f"student{i + 1:04}@example.test",
                    first_name=rng.choice(first_names),
                    last_name=rng.choice(last_names),
                    role="STUDENT",
                    phone=f"+000100{i + 1:06}",
                    password=password_hash if i == 0 else "!",
                    date_joined=timezone.make_aware(datetime.combine(first, time())),
                )
                for i in range(count)
            ],
            batch_size=500,
        )

        profiles = []
        probabilities = []
        for i, student in enumerate(students):
            bus_index = i // 50
            route = routes[bus_index % len(routes)]
            pickup_list = route_pickup_stops[route.id]
            chosen_stop = pickup_list[i % len(pickup_list)]
            profiles.append(
                StudentProfile(
                    user=student,
                    roll_number=f"SYN26-{i + 1:05}",
                    department=departments[i % len(departments)],
                    semester=1 + i % 8,
                    assigned_bus=buses[bus_index],
                    assigned_route=route,
                    default_stop=chosen_stop,
                    address=f"Synthetic UET cohort {route.code}, {chosen_stop.name}",
                    emergency_contact=f"+000900{i + 1:06}",
                    rfid_card_uid=f"SYN-RFID-{i + 1:08}",
                    is_synthetic=True,
                )
            )
            probabilities.append(rng.uniform(.72, .98) if i % 10 else rng.uniform(.35, .6))
        StudentProfile.objects.bulk_create(profiles, batch_size=500)

        day = first
        while day <= last:
            operating = day.weekday() < 5
            weather = rng.choices(["CLEAR", "RAIN", "FOG"], weights=[.75, .2, .05])[0]
            exam = 14 <= day.day <= 18
            ServiceDay.objects.create(date=day, is_operating_day=operating, weather=weather, is_exam_day=exam, is_synthetic=True)
            if operating:
                records = []
                for i, student in enumerate(students):
                    bus_index = i // 50
                    probability = probabilities[i] - (.13 if weather != "CLEAR" else 0) - (.06 if day.weekday() == 4 else 0) + (.07 if exam else 0)
                    if i % 17 == 0:
                        probability -= day.day * .012
                    present = rng.random() < max(.1, min(.99, probability))
                    for schedule in schedules[bus_index]:
                        attended = present and (schedule.shift_type == "MORNING" or rng.random() > .08)
                        delay = max(0, int(rng.gauss(3 + (10 if weather != "CLEAR" else 0), 4)))
                        state = ("LATE" if delay > 10 else "PRESENT") if attended else "ABSENT"
                        dep_t = schedule.departure_time
                        boarded = (
                            timezone.make_aware(datetime.combine(day, dep_t)) + timedelta(minutes=delay)
                            if (attended and dep_t is not None)
                            else None
                        )
                        records.append(
                            Attendance(
                                student=student,
                                bus=buses[bus_index],
                                schedule=schedule,
                                stop=profiles[i].default_stop,
                                date=day,
                                boarded_at=boarded,
                                status=state,
                                verification_method="SYNTHETIC",
                                weather=weather,
                                is_exam_day=exam,
                                delay_minutes=delay,
                                is_synthetic=True,
                                verified_by_driver=drivers[bus_index] if attended else None,
                            )
                        )
                Attendance.objects.bulk_create(records, batch_size=1000)

                driver_records = []
                for i, bus in enumerate(buses):
                    for schedule in schedules[i]:
                        cin = (
                            timezone.make_aware(datetime.combine(day, schedule.departure_time)) - timedelta(minutes=10)
                            if schedule.departure_time
                            else None
                        )
                        cout = (
                            timezone.make_aware(datetime.combine(day, schedule.expected_arrival_time))
                            if schedule.expected_arrival_time
                            else None
                        )
                        driver_records.append(
                            DriverAttendance(
                                driver=drivers[i],
                                schedule=schedule,
                                date=day,
                                check_in_time=cin,
                                check_out_time=cout,
                            )
                        )
                DriverAttendance.objects.bulk_create(driver_records, batch_size=500)
                # Note: Synthetic GPS telemetry is intentionally paused until UET stop coordinates are approved.
                self.stdout.write(f"Generated UET synthetic attendance: {day}")
            day += timedelta(days=1)

        comments = [
            (5, "Excellent safe driver. The bus was clean and on time."),
            (4, "Good comfortable ride, friendly driver."),
            (3, "Average ride; seats were crowded."),
            (2, "Bus was late and the AC was broken."),
            (1, "Reckless driving and very late arrival. Please review safety."),
        ]
        feedbacks = []
        for i in range(min(count, 900)):
            rating, comment = rng.choice(comments)
            sentiment = nlp_engine.analyze_feedback(comment, rating)
            feedbacks.append(
                Feedback(
                    student=students[i],
                    bus=buses[i // 50],
                    route=routes[(i // 50) % len(routes)],
                    rating=rating,
                    comment=comment,
                    sentiment_score=sentiment["sentiment_score"],
                    sentiment_label=sentiment["sentiment_label"],
                    category="OTHER",
                )
            )
        Feedback.objects.bulk_create(feedbacks, batch_size=500)
        Feedback.objects.filter(student__student_profile__is_synthetic=True).update(
            created_at=timezone.make_aware(datetime.combine(last, time(18)))
        )

        # Link preserved non-synthetic interactive students cleanly if present without inventing profiles
        Notification.objects.get_or_create(
            title="Welcome to UET Lahore UniRide",
            defaults={
                "message": "Official Route-1 through Route-22 schedules (excluding Route-2A) are loaded. Stop GPS coordinates await review approval.",
                "target_role": "ALL",
            },
        )
        local = Path(os.environ.get("DEMO_PRIVATE_DIR", settings.BASE_DIR.parent / ".local"))
        local.mkdir(parents=True, exist_ok=True)
        (local / "demo-credentials.json").write_text(
            json.dumps(
                {
                    "password": password,
                    "admin": "demo.admin",
                    "driver": "demo.driver001",
                    "student": "demo.student0001",
                    "note": "Only these three demo accounts have enabled passwords. Keep this file private.",
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    def export(self, output: Path, first: date, last: date, seed: int) -> None:
        exports = {
            "students": (StudentProfile.objects.filter(is_synthetic=True).order_by("user_id"), ["user_id", "roll_number", "user__first_name", "user__last_name", "user__email", "user__phone", "rfid_card_uid", "department", "semester", "assigned_route_id", "assigned_bus_id", "default_stop_id", "address", "emergency_contact", "bus_pass_active", "is_synthetic"]),
            "attendance": (Attendance.objects.filter(is_synthetic=True, date__range=(first, last)).order_by("date", "student_id", "schedule_id"), ["student_id", "schedule_id", "bus_id", "stop_id", "date", "boarded_at", "status", "weather", "is_exam_day", "delay_minutes", "verification_method", "is_synthetic"]),
            "service_calendar": (ServiceDay.objects.filter(date__range=(first, last)).order_by("date"), ["date", "is_operating_day", "weather", "is_exam_day", "is_synthetic"]),
            "routes": (Route.objects.exclude(code="Route-2A").order_by("sort_order", "id"), ["id", "code", "name", "origin", "destination", "morning_total_duration_raw", "afternoon_total_duration_raw", "total_distance_km", "estimated_duration_min"]),
            "stops": (Stop.objects.order_by("id"), ["id", "code", "name", "latitude", "longitude", "address", "is_blank_label"]),
            "route_stops": (RouteStop.objects.order_by("route__sort_order", "shift_direction", "sequence_order"), ["route_id", "stop_id", "shift_direction", "sequence_order", "raw_stop_name", "scheduled_time_raw", "interval_raw", "interval_minutes"]),
            "buses": (Bus.objects.filter(registration_plate__startswith="SYN-").order_by("id"), ["id", "bus_number", "registration_plate", "capacity", "model_name", "status"]),
            "drivers": (DriverProfile.objects.filter(license_number__startswith="SYN-").order_by("user_id"), ["user_id", "user__first_name", "user__last_name", "license_number", "experience_years", "assigned_bus_id"]),
            "schedules": (Schedule.objects.filter(bus__registration_plate__startswith="SYN-").order_by("id"), ["id", "bus_id", "route_id", "driver_id", "shift_type", "departure_time_raw", "expected_arrival_time_raw", "total_duration_raw", "operating_days"]),
            "driver_attendance": (DriverAttendance.objects.filter(date__range=(first, last), driver__username__startswith="demo.driver").order_by("date", "schedule_id"), ["driver_id", "schedule_id", "date", "check_in_time", "check_out_time"]),
            "gps_telemetry": (GpsTelemetryLog.objects.filter(source="SYNTHETIC", recorded_at__date__range=(first, last)).order_by("recorded_at", "bus_id"), ["bus_id", "route_id", "latitude", "longitude", "speed", "recorded_at", "source"]),
            "feedback": (Feedback.objects.filter(student__student_profile__is_synthetic=True).order_by("id"), ["student_id", "bus_id", "route_id", "rating", "category", "comment", "sentiment_score", "sentiment_label", "created_at"]),
        }
        manifest = {
            "synthetic": True,
            "generator_version": 2,
            "uet_lahore_routes": 22,
            "route_2a_excluded": True,
            "gps_coordinates_approved": False,
            "seed": seed,
            "month": first.strftime("%Y-%m"),
            "timezone": "Asia/Karachi",
            "files": {},
        }
        for name, (queryset, fields) in exports.items():
            path = output / f"{name}.csv"
            total = 0
            with path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(fields)
                for row in queryset.values_list(*fields).iterator(chunk_size=2000):
                    writer.writerow(row)
                    total += 1
            manifest["files"][path.name] = {"rows": total, "columns": fields, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        expected = exports["students"][0].count() * ServiceDay.objects.filter(date__range=(first, last), is_operating_day=True).count() * 2
        if manifest["files"]["attendance.csv"]["rows"] != expected:
            raise CommandError(f"Attendance integrity failure: expected {expected} rows.")
        manifest["expected_attendance_rows"] = expected
        (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
