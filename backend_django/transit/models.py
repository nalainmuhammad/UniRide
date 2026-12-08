"""
UniRide CTMS v2.0 — Transit Models
Comprehensive relational transit models porting legacy ASP.NET entities:
Bus, Route, Stop, RouteStop, Schedule, Attendance, Booking, Waitlist, Feedback.
"""

from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


class Bus(models.Model):
    """
    Fleet vehicle representation ported from legacy Bus.cs.
    Tracks real-time GPS telemetry, seating capacity, and mechanical status.
    """

    class Status(models.TextChoices):
        INACTIVE = "INACTIVE", "Inactive"
        EN_ROUTE = "EN_ROUTE", "En Route"
        DELAYED = "DELAYED", "Delayed"
        MAINTENANCE = "MAINTENANCE", "In Maintenance"

    bus_number = models.CharField(max_length=50, unique=True)
    registration_plate = models.CharField(max_length=50, unique=True)
    capacity = models.PositiveIntegerField(default=50)
    current_occupancy = models.PositiveIntegerField(default=0)
    model_name = models.CharField(max_length=100, default="Coaster Hino 2024")
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.INACTIVE)
    
    # Real-time Telemetry (nullable until real or approved coordinates are provided)
    current_latitude = models.FloatField(null=True, blank=True, default=None)
    current_longitude = models.FloatField(null=True, blank=True, default=None)
    current_speed = models.FloatField(default=0.0)  # km/h
    last_telemetry_at = models.DateTimeField(auto_now=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "buses"
        ordering = ["bus_number"]
        verbose_name_plural = "Buses"

    def __str__(self) -> str:
        return f"Bus {self.bus_number} [{self.status}] ({self.current_occupancy}/{self.capacity} seats)"

    @property
    def available_seats(self) -> int:
        return max(0, self.capacity - self.current_occupancy)


class Stop(models.Model):
    """
    Geospatial pickup/drop-off stop point preserving exact source labels.
    Duplicate literal labels across corridors or blank source cells are supported.
    """
    name = models.CharField(max_length=200, blank=True, default="")
    code = models.CharField(max_length=40, unique=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    address = models.CharField(max_length=255, blank=True)
    is_blank_label = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "stops"
        ordering = ["name", "code"]

    def __str__(self) -> str:
        return f"{self.name or '[Blank Stop]'} ({self.code})"


class Route(models.Model):
    """
    Fleet transit route connecting stops and UET Lahore campus.
    Preserves official morning/afternoon totals literally.
    """
    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=20, unique=True)
    route_number = models.CharField(max_length=16, blank=True, default="")
    sort_order = models.PositiveIntegerField(default=0)
    origin = models.CharField(max_length=150, blank=True, default="")
    destination = models.CharField(max_length=150, blank=True, default="")
    morning_total_duration_raw = models.CharField(max_length=20, blank=True, default="")
    afternoon_total_duration_raw = models.CharField(max_length=20, blank=True, default="")
    total_distance_km = models.FloatField(null=True, blank=True, default=None)
    estimated_duration_min = models.PositiveIntegerField(null=True, blank=True, default=None)
    polyline_coordinates = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "routes"
        ordering = ["sort_order", "code"]

    def __str__(self) -> str:
        return f"{self.code} — {self.name} ({self.origin} ➔ {self.destination})"


class RouteStop(models.Model):
    """
    Ordered sequence of stops defining a route per shift direction.
    Allows repeated stop visits within the same route and nullable timings/distances.
    """
    class ShiftDirection(models.TextChoices):
        MORNING = "MORNING", "Morning"
        AFTERNOON = "AFTERNOON", "Afternoon"

    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name="route_stops")
    stop = models.ForeignKey(Stop, on_delete=models.CASCADE, related_name="route_stops")
    shift_direction = models.CharField(max_length=12, choices=ShiftDirection.choices, default=ShiftDirection.MORNING)
    sequence_order = models.PositiveIntegerField()
    raw_stop_name = models.CharField(max_length=200, blank=True, default="")
    scheduled_time_raw = models.CharField(max_length=20, blank=True, default="")
    scheduled_time = models.TimeField(null=True, blank=True)
    interval_raw = models.CharField(max_length=20, blank=True, default="")
    interval_minutes = models.IntegerField(null=True, blank=True)
    distance_from_start_km = models.FloatField(null=True, blank=True, default=None)
    estimated_minutes_from_start = models.IntegerField(null=True, blank=True, default=None)

    class Meta:
        db_table = "route_stops"
        ordering = ["route", "shift_direction", "sequence_order"]
        constraints = [
            models.UniqueConstraint(
                fields=["route", "shift_direction", "sequence_order"],
                name="route_shift_sequence_unique",
            )
        ]

    def __str__(self) -> str:
        label = self.raw_stop_name or self.stop.name or "[Blank Stop]"
        return f"{self.route.code} [{self.shift_direction}] #{self.sequence_order}: {label}"


class Schedule(models.Model):
    """
    Shift and timetable assigning driver and bus to a specific route.
    Boundary times are nullable where official route data has blanks.
    """
    class ShiftType(models.TextChoices):
        MORNING = "MORNING", "Morning"
        AFTERNOON = "AFTERNOON", "Afternoon"
        EVENING = "EVENING", "Evening"
        SPECIAL = "SPECIAL", "Special Event"

    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name="schedules")
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name="schedules")
    driver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="assigned_schedules")
    shift_type = models.CharField(max_length=15, choices=ShiftType.choices, default=ShiftType.MORNING)
    departure_time = models.TimeField(null=True, blank=True)
    expected_arrival_time = models.TimeField(null=True, blank=True)
    departure_time_raw = models.CharField(max_length=20, blank=True, default="")
    expected_arrival_time_raw = models.CharField(max_length=20, blank=True, default="")
    total_duration_raw = models.CharField(max_length=20, blank=True, default="")
    operating_days = models.CharField(max_length=50, default="Mon,Tue,Wed,Thu,Fri")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "schedules"
        ordering = ["route", "shift_type", "departure_time"]

    def __str__(self) -> str:
        return f"[{self.shift_type}] {self.route.code} - Bus {self.bus.bus_number} (Dep: {self.departure_time})"


class Attendance(models.Model):
    """
    Boarding attendance record ported from legacy Attendance.cs.
    Verified via TOTP QR Code / RFID with Counting Bloom Filter pre-check.
    """
    class Status(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        LATE = "LATE", "Late Boarding"
        CANCELLED = "CANCELLED", "Cancelled"
        ABSENT = "ABSENT", "Absent"

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendances")
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name="attendances")
    stop = models.ForeignKey(Stop, on_delete=models.SET_NULL, null=True, related_name="attendances")
    date = models.DateField(default=timezone.localdate, db_index=True)
    boarded_at = models.DateTimeField(default=timezone.now, null=True, blank=True)
    schedule = models.ForeignKey(Schedule, on_delete=models.PROTECT, null=True, blank=True, related_name="attendances")
    verification_method = models.CharField(max_length=16, default="QR_SIGNED")
    synced_from_offline = models.BooleanField(default=False)
    weather = models.CharField(max_length=16, default="CLEAR")
    is_exam_day = models.BooleanField(default=False)
    delay_minutes = models.PositiveIntegerField(default=0)
    is_synthetic = models.BooleanField(default=False)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PRESENT)
    qr_hash_token = models.CharField(max_length=128, blank=True)
    verified_by_driver = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="inspected_attendances"
    )

    class Meta:
        db_table = "attendances"
        ordering = ["-boarded_at"]
        constraints = [
            models.UniqueConstraint(fields=["student", "schedule", "date"], name="attendance_student_trip_date"),
            models.UniqueConstraint(fields=["qr_hash_token"], condition=~models.Q(qr_hash_token=""), name="attendance_token_once"),
        ]

    def __str__(self) -> str:
        return f"{self.date} — {self.student.get_full_name()} on Bus {self.bus.bus_number}"


class Booking(models.Model):
    """
    Seat reservation for students, managed via C# AVL Tree seat allocator.
    """
    class Status(models.TextChoices):
        CONFIRMED = "CONFIRMED", "Confirmed"
        CANCELLED = "CANCELLED", "Cancelled"
        COMPLETED = "COMPLETED", "Completed"

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="seat_bookings")
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name="seat_bookings")
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name="seat_bookings")
    seat_number = models.PositiveIntegerField()
    booking_date = models.DateField()
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.CONFIRMED)
    booked_at = models.DateTimeField(auto_now_add=True)
    schedule = models.ForeignKey(Schedule, on_delete=models.PROTECT, null=True, blank=True, related_name="bookings")

    class Meta:
        db_table = "seat_bookings"
        constraints = [
            models.UniqueConstraint(fields=["schedule", "seat_number", "booking_date"], condition=models.Q(status="CONFIRMED"), name="booking_active_seat"),
            models.UniqueConstraint(fields=["student", "schedule", "booking_date"], condition=models.Q(status="CONFIRMED"), name="booking_active_student"),
        ]
        ordering = ["-booking_date", "seat_number"]

    def __str__(self) -> str:
        return f"Seat {self.seat_number} on Bus {self.bus.bus_number} for {self.student.get_full_name()} ({self.booking_date})"


class Waitlist(models.Model):
    """
    Priority waitlist for over-subscribed bus routes.
    Managed via C# Max-Heap priority queue.
    """
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="waitlists")
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name="waitlists")
    priority_score = models.FloatField(default=1.0)
    created_at = models.DateTimeField(auto_now_add=True)
    is_allocated = models.BooleanField(default=False)
    schedule = models.ForeignKey(Schedule, on_delete=models.PROTECT, null=True, blank=True, related_name="waitlist")
    booking_date = models.DateField(default=timezone.localdate)

    class Meta:
        db_table = "waitlists"
        ordering = ["-priority_score", "created_at"]
        constraints = [models.UniqueConstraint(fields=["student", "schedule", "booking_date"], condition=models.Q(is_allocated=False), name="waitlist_active_student")]

    def __str__(self) -> str:
        return f"Waitlist {self.student.get_full_name()} for Bus {self.bus.bus_number} (Score: {self.priority_score})"


class Feedback(models.Model):
    """
    Student trip feedback ported from legacy Feedback.cs.
    Enriched with real-time NLP sentiment scoring (IDS Feature Option C).
    """
    class Category(models.TextChoices):
        PUNCTUALITY = "PUNCTUALITY", "Punctuality & Timing"
        DRIVING = "DRIVING", "Driver Safety & Behavior"
        COMFORT = "COMFORT", "Vehicle Comfort & AC"
        CROWDING = "CROWDING", "Overcrowding & Seating"
        OTHER = "OTHER", "Other"

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="trip_feedbacks")
    bus = models.ForeignKey(Bus, on_delete=models.SET_NULL, null=True, blank=True, related_name="feedbacks")
    route = models.ForeignKey(Route, on_delete=models.SET_NULL, null=True, blank=True, related_name="feedbacks")
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    comment = models.TextField(blank=True)
    
    # NLP Sentiment Pipeline Fields
    sentiment_score = models.FloatField(default=0.0)  # -1.0 (very negative) to +1.0 (very positive)
    sentiment_label = models.CharField(max_length=15, default="NEUTRAL")  # POSITIVE, NEUTRAL, NEGATIVE
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "trip_feedbacks"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.rating}★ [{self.sentiment_label}] by {self.student.get_full_name()}"


class DriverAttendance(models.Model):
    driver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    schedule = models.ForeignKey(Schedule, on_delete=models.PROTECT)
    date = models.DateField(default=timezone.localdate)
    check_in_time = models.DateTimeField(default=timezone.now, null=True, blank=True)
    check_out_time = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=[("PRESENT", "Present"), ("LATE", "Late"), ("ABSENT", "Absent"), ("LEAVE", "Leave")], default="PRESENT")
    verification_method = models.CharField(max_length=16, default="DRIVER")
    marked_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="marked_driver_attendance")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["driver", "schedule", "date"], name="driver_shift_once")]
        ordering = ["-date", "-check_in_time"]


class GpsTelemetryLog(models.Model):
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE, related_name="gps_logs")
    route = models.ForeignKey(Route, on_delete=models.SET_NULL, null=True, blank=True)
    latitude = models.FloatField(validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.FloatField(validators=[MinValueValidator(-180), MaxValueValidator(180)])
    speed = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(200)])
    recorded_at = models.DateTimeField(default=timezone.now, db_index=True)
    source = models.CharField(max_length=16, default="DRIVER")

    class Meta:
        ordering = ["-recorded_at"]


class ServiceDay(models.Model):
    date = models.DateField(unique=True)
    is_operating_day = models.BooleanField(default=True)
    weather = models.CharField(max_length=16, default="CLEAR")
    is_exam_day = models.BooleanField(default=False)
    is_synthetic = models.BooleanField(default=False)

    class Meta:
        ordering = ["date"]
