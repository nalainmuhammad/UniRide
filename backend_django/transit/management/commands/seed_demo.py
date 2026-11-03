"""Reproducible synthetic campus data. No real student information is used."""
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
from transit.services.graph import haversine
from ids_analytics.sentiment_engine import nlp_engine


class Command(BaseCommand):
    help = "Generate >=3,000 synthetic students, one calendar month, and documented CSV exports."

    def add_arguments(self, parser):
        parser.add_argument("--students", type=int, default=3000)
        parser.add_argument("--month", default="2026-09")
        parser.add_argument("--seed", type=int, default=42)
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
        if StudentProfile.objects.filter(is_synthetic=True).count():
            actual = StudentProfile.objects.filter(is_synthetic=True).count()
            if actual != count or not Attendance.objects.filter(is_synthetic=True, date__range=(first, last)).exists():
                raise CommandError("A different synthetic dataset already exists. Use a separate database to generate another cohort/month.")
            self.stdout.write("Existing dataset found; exporting without duplicating records.")
        else:
            with transaction.atomic():
                self.generate(count, first, last, rng)
        self.export(output, first, last, options["seed"])
        self.stdout.write(self.style.SUCCESS(f"Dataset verified and exported to {output}"))

    def generate(self, count, first, last, rng):
        password = os.environ.get("DEMO_PASSWORD") or secrets.token_urlsafe(18)
        password_hash = make_password(password)
        admin, created = User.objects.get_or_create(username="demo.admin", defaults={"email": "admin@example.test", "first_name": "Demo", "last_name": "Administrator", "role": "ADMIN", "is_staff": True, "is_superuser": True, "password": password_hash})
        if not created:
            raise CommandError("demo.admin already exists; refusing to overwrite an account.")
        terminal = Stop.objects.create(name="Demo Campus Terminal", code="SYN-CAMPUS", latitude=33.6555, longitude=73.0153, address="Synthetic campus terminal")
        areas = ["Saddar", "Faizabad", "G-11", "F-10", "Blue Area", "I-8", "Bahria", "Chaklala", "Satellite Town", "PWD", "Rawat", "G-13"]
        routes, pickup_stops = [], []
        for index, area in enumerate(areas):
            angle = index * math.tau / len(areas)
            radius = .05 + index % 4 * .018
            stops = []
            for j in range(4):
                scale = 1 - j * .2
                stop = Stop.objects.create(name=f"{area} Demo Stop {j + 1}", code=f"SYN-{index + 1:02}-{j + 1}", latitude=round(terminal.latitude + math.sin(angle) * radius * scale, 6), longitude=round(terminal.longitude + math.cos(angle) * radius * scale, 6), address=f"Synthetic pickup zone {j + 1}, {area}")
                stops.append(stop)
            route = Route.objects.create(code=f"R-{index + 1:02}", name=f"{area} Campus Link", origin=stops[0].name, destination=terminal.name,
                estimated_duration_min=35 + index % 5 * 5, polyline_coordinates=[[s.latitude, s.longitude] for s in [*stops, terminal]])
            total = 0
            for sequence, stop in enumerate([*stops, terminal]):
                if sequence:
                    prev = stops[sequence - 1]
                    total += haversine({"latitude": prev.latitude, "longitude": prev.longitude}, {"latitude": stop.latitude, "longitude": stop.longitude}) * 1.2
                RouteStop.objects.create(route=route, stop=stop, sequence_order=sequence + 1, distance_from_start_km=total, estimated_minutes_from_start=sequence * 9)
            route.total_distance_km = round(total, 2)
            route.save(update_fields=["total_distance_km"])
            routes.append(route)
            pickup_stops.append(stops)
        bus_count = math.ceil(count / 50)
        buses, drivers, schedules = [], [], []
        for i in range(bus_count):
            route = routes[i % 12]
            bus = Bus.objects.create(bus_number=f"BUS-{i + 1:03}", registration_plate=f"SYN-ICT-{i + 1:04}", capacity=50, status="INACTIVE", model_name="Synthetic 50-seat campus coach", current_latitude=terminal.latitude, current_longitude=terminal.longitude)
            driver = User.objects.create(username=f"demo.driver{i + 1:03}", email=f"driver{i + 1:03}@example.test", role="DRIVER", first_name="Demo Driver", last_name=f"{i + 1:03}", password=password_hash if i == 0 else "!", phone=f"+000200{i + 1:06}")
            DriverProfile.objects.create(user=driver, license_number=f"SYN-LICENSE-{i + 1:04}", assigned_bus=bus, experience_years=3 + i % 15)
            pair = []
            for shift, departure, arrival in [("MORNING", time(7, 10), time(8, 10)), ("EVENING", time(16, 10), time(17, 10))]:
                pair.append(Schedule.objects.create(bus=bus, driver=driver, route=route, shift_type=shift, departure_time=departure, expected_arrival_time=arrival))
            buses.append(bus)
            drivers.append(driver)
            schedules.append(pair)
        first_names = ["Ayesha", "Bilal", "Hamza", "Fatima", "Ali", "Zainab", "Hassan", "Maryam", "Usman", "Hira", "Ahmed", "Sana", "Daniyal", "Noor", "Omar", "Iqra"]
        last_names = ["Khan", "Malik", "Ahmed", "Tariq", "Raza", "Iqbal", "Shah", "Siddiqui", "Butt", "Akhtar", "Qureshi", "Javed"]
        departments = ["Computer Science", "Software Engineering", "Artificial Intelligence", "Data Science", "Electrical Engineering", "Business Administration"]
        students = User.objects.bulk_create([User(username=f"demo.student{i + 1:04}", email=f"student{i + 1:04}@example.test", first_name=rng.choice(first_names), last_name=rng.choice(last_names), role="STUDENT", phone=f"+000100{i + 1:06}", password=password_hash if i == 0 else "!", date_joined=timezone.make_aware(datetime.combine(first, time()))) for i in range(count)], batch_size=500)
        profiles = []
        probabilities = []
        for i, student in enumerate(students):
            bus_index = i // 50
            route_index = bus_index % 12
            profiles.append(StudentProfile(user=student, roll_number=f"SYN26-{i + 1:05}", department=departments[i % len(departments)], semester=1 + i % 8,
                assigned_bus=buses[bus_index], assigned_route=routes[route_index], default_stop=pickup_stops[route_index][i % 4], address=f"Synthetic residence zone {1 + i % 100}", emergency_contact=f"+000900{i + 1:06}", rfid_card_uid=f"SYN-RFID-{i + 1:08}", is_synthetic=True))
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
                        boarded = timezone.make_aware(datetime.combine(day, schedule.departure_time)) + timedelta(minutes=delay) if attended else None
                        records.append(Attendance(student=student, bus=buses[bus_index], schedule=schedule, stop=profiles[i].default_stop, date=day,
                            boarded_at=boarded, status=state, verification_method="SYNTHETIC", weather=weather, is_exam_day=exam,
                            delay_minutes=delay, is_synthetic=True, verified_by_driver=drivers[bus_index] if attended else None))
                Attendance.objects.bulk_create(records, batch_size=1000)
                driver_records, logs = [], []
                for i, bus in enumerate(buses):
                    for schedule in schedules[i]:
                        driver_records.append(DriverAttendance(driver=drivers[i], schedule=schedule, date=day, check_in_time=timezone.make_aware(datetime.combine(day, schedule.departure_time)) - timedelta(minutes=10), check_out_time=timezone.make_aware(datetime.combine(day, schedule.expected_arrival_time))))
                    for j in range(24):
                        stop = pickup_stops[i % 12][j % 4]
                        logs.append(GpsTelemetryLog(bus=bus, route=routes[i % 12], latitude=stop.latitude + rng.uniform(-.0003, .0003), longitude=stop.longitude + rng.uniform(-.0003, .0003), speed=round(rng.uniform(3, 10) if j % 4 == 1 else rng.uniform(25, 55), 1), recorded_at=timezone.make_aware(datetime.combine(day, time(7, j * 2))), source="SYNTHETIC"))
                DriverAttendance.objects.bulk_create(driver_records, batch_size=500)
                GpsTelemetryLog.objects.bulk_create(logs, batch_size=1000)
                self.stdout.write(f"Generated attendance and telemetry: {day}")
            day += timedelta(days=1)
        comments = [(5, "Excellent safe driver. The bus was clean and on time."), (4, "Good comfortable ride, friendly driver."), (3, "Average ride; seats were crowded."), (2, "Bus was late and the AC was broken."), (1, "Reckless driving and very late arrival. Please review safety.")]
        feedbacks = []
        for i in range(min(count, 900)):
            rating, comment = rng.choice(comments)
            sentiment = nlp_engine.analyze_feedback(comment, rating)
            feedbacks.append(Feedback(student=students[i], bus=buses[i // 50], route=routes[(i // 50) % 12], rating=rating, comment=comment, sentiment_score=sentiment["sentiment_score"], sentiment_label=sentiment["sentiment_label"], category="OTHER"))
        Feedback.objects.bulk_create(feedbacks, batch_size=500)
        Feedback.objects.filter(student__student_profile__is_synthetic=True).update(created_at=timezone.make_aware(datetime.combine(last, time(18))))
        Notification.objects.create(title="Welcome to the UniRide demonstration", message="All sample identities and September records are synthetic. Live actions are saved to this database.", target_role="ALL")
        local = Path(os.environ.get("DEMO_PRIVATE_DIR", settings.BASE_DIR.parent / ".local"))
        local.mkdir(parents=True, exist_ok=True)
        (local / "demo-credentials.json").write_text(json.dumps({"password": password, "admin": "demo.admin", "driver": "demo.driver001", "student": "demo.student0001", "note": "Only these three demo accounts have enabled passwords. Keep this file private."}, indent=2), encoding="utf-8")

    def export(self, output: Path, first: date, last: date, seed: int) -> None:
        exports = {
            "students": (StudentProfile.objects.filter(is_synthetic=True).order_by("user_id"), ["user_id", "roll_number", "user__first_name", "user__last_name", "user__email", "user__phone", "rfid_card_uid", "department", "semester", "assigned_route_id", "assigned_bus_id", "default_stop_id", "address", "emergency_contact", "bus_pass_active", "is_synthetic"]),
            "attendance": (Attendance.objects.filter(is_synthetic=True, date__range=(first, last)).order_by("date", "student_id", "schedule_id"), ["student_id", "schedule_id", "bus_id", "stop_id", "date", "boarded_at", "status", "weather", "is_exam_day", "delay_minutes", "verification_method", "is_synthetic"]),
            "service_calendar": (ServiceDay.objects.filter(date__range=(first, last)).order_by("date"), ["date", "is_operating_day", "weather", "is_exam_day", "is_synthetic"]),
            "routes": (Route.objects.filter(pk__in=StudentProfile.objects.filter(is_synthetic=True).values("assigned_route_id")).order_by("id"), ["id", "code", "name", "origin", "destination", "total_distance_km", "estimated_duration_min"]),
            "stops": (Stop.objects.filter(code__startswith="SYN-").order_by("id"), ["id", "code", "name", "latitude", "longitude", "address"]),
            "route_stops": (RouteStop.objects.filter(stop__code__startswith="SYN-").order_by("route_id", "sequence_order"), ["route_id", "stop_id", "sequence_order", "distance_from_start_km", "estimated_minutes_from_start"]),
            "buses": (Bus.objects.filter(registration_plate__startswith="SYN-").order_by("id"), ["id", "bus_number", "registration_plate", "capacity", "model_name", "status"]),
            "drivers": (DriverProfile.objects.filter(license_number__startswith="SYN-").order_by("user_id"), ["user_id", "user__first_name", "user__last_name", "license_number", "experience_years", "assigned_bus_id"]),
            "schedules": (Schedule.objects.filter(bus__registration_plate__startswith="SYN-").order_by("id"), ["id", "bus_id", "route_id", "driver_id", "shift_type", "departure_time", "expected_arrival_time", "operating_days"]),
            "driver_attendance": (DriverAttendance.objects.filter(date__range=(first, last), driver__username__startswith="demo.driver").order_by("date", "schedule_id"), ["driver_id", "schedule_id", "date", "check_in_time", "check_out_time"]),
            "gps_telemetry": (GpsTelemetryLog.objects.filter(source="SYNTHETIC", recorded_at__date__range=(first, last)).order_by("recorded_at", "bus_id"), ["bus_id", "route_id", "latitude", "longitude", "speed", "recorded_at", "source"]),
            "feedback": (Feedback.objects.filter(student__student_profile__is_synthetic=True).order_by("id"), ["student_id", "bus_id", "route_id", "rating", "category", "comment", "sentiment_score", "sentiment_label", "created_at"]),
        }
        manifest = {"synthetic": True, "generator_version": 1, "seed": seed, "month": first.strftime("%Y-%m"), "timezone": "Asia/Karachi", "files": {}}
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
