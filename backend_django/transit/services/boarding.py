"""Server-issued passes. The database, never a probabilistic filter, authorizes boarding."""
import base64
import hashlib
import io
import secrets
from datetime import timedelta
import qrcode
from asgiref.sync import async_to_sync
from django.core import signing
from django.core.cache import cache
from django.db import transaction, IntegrityError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError, PermissionDenied, APIException
from dsa_client.client import dsa_client
from transit.models import Attendance, Schedule, Bus, Booking


class Conflict(APIException):
    status_code = 409
    default_detail = "This operation conflicts with the current trip state."
    default_code = "conflict"


def _bloom_cache_key(schedule_id: int, day) -> str:
    return f"uniride:active_passes:{schedule_id}:{day.isoformat()}"


def require_driver(user, schedule: Schedule) -> None:
    if not user.is_fleet_admin and not (user.is_driver and schedule.driver_id == user.id):
        raise PermissionDenied("Only the assigned driver or an administrator can operate this trip.")


def validate_service_date(schedule: Schedule, day) -> None:
    from transit.models import ServiceDay
    weekday = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[day.weekday()]
    if not schedule.is_active or not schedule.route.is_active or not schedule.bus.is_active or schedule.bus.status == "MAINTENANCE":
        raise ValidationError("This trip is unavailable.")
    calendar_day = ServiceDay.objects.filter(date=day).first()
    if weekday not in schedule.operating_days.split(",") or (calendar_day and not calendar_day.is_operating_day):
        raise ValidationError("This trip does not operate on the selected date.")


def eligible_student(user, schedule: Schedule, day) -> None:
    if not user.is_student or not hasattr(user, "student_profile") or not user.student_profile.bus_pass_active:
        raise PermissionDenied("An active student transport pass is required.")
    if user.student_profile.assigned_route_id != schedule.route_id and not Booking.objects.filter(student=user, schedule=schedule, booking_date=day, status="CONFIRMED").exists():
        raise PermissionDenied("Choose a trip on your assigned route or reserve a seat first.")


def issue_pass(user, schedule: Schedule) -> dict:
    today = timezone.localdate()
    validate_service_date(schedule, today)
    eligible_student(user, schedule, today)
    token = signing.dumps(
        {"student": user.id, "schedule": schedule.id, "date": today.isoformat(), "nonce": secrets.token_hex(12)},
        salt="uniride.boarding.v1",
        compress=True,
    )
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    key = _bloom_cache_key(schedule.id, today)
    active = list(cache.get(key) or [])
    active.append(token_hash)
    cache.set(key, active[-5000:], 90)
    buffer = io.BytesIO()
    qrcode.make(token).save(buffer, format="PNG")
    return {
        "token": token,
        "expires_at": (timezone.now() + timedelta(seconds=30)).isoformat(),
        "expires_in": 30,
        "qr_image": "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode(),
        "student_name": user.get_full_name(),
        "roll_number": user.student_profile.roll_number,
        "schedule_id": schedule.id,
    }


def precheck_pass(token: str, schedule_id: int) -> dict:
    """Pre-screen a boarding pass token using the C# Bloom filter before exact verification."""
    today = timezone.localdate()
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    active_tokens = list(cache.get(_bloom_cache_key(schedule_id, today)) or [])
    if not active_tokens:
        return {
            "precheckExecuted": False,
            "mightBeValid": True,
            "definitelyNotPresent": False,
            "requiresExactVerification": True,
            "reason": "No cached active-pass snapshot for this trip yet; proceeding directly to exact check.",
        }
    result = async_to_sync(dsa_client.verify_bloom_pass)(token_hash, active_tokens)
    return {**result, "precheckExecuted": True, "activeSnapshotSize": len(active_tokens)}


@transaction.atomic
def check_in(driver, token: str, schedule_id: int, stop_id=None, synced_from_offline: bool = False) -> Attendance:
    schedule = get_object_or_404(Schedule.objects.select_for_update().select_related("bus", "route"), pk=schedule_id)
    require_driver(driver, schedule)
    validate_service_date(schedule, timezone.localdate())
    # Bloom-filter pre-screen for quick filtering (never grants access on its own)
    _ = precheck_pass(token, schedule_id)
    try:
        payload = signing.loads(token, salt="uniride.boarding.v1", max_age=30)
    except signing.BadSignature:
        raise ValidationError({"qr_token": "The pass is invalid or expired. Ask the student to refresh it."})
    if payload.get("schedule") != schedule.id or payload.get("date") != timezone.localdate().isoformat():
        raise ValidationError("This pass belongs to another trip or date.")
    from core.models import User
    student = get_object_or_404(User.objects.select_related("student_profile"), pk=payload.get("student"), is_active=True, role="STUDENT")
    eligible_student(student, schedule, timezone.localdate())
    if stop_id and not schedule.route.route_stops.filter(stop_id=stop_id).exists():
        raise ValidationError({"stop_id": "Stop is not on this route."})
    today = timezone.localdate()
    if Attendance.objects.filter(student=student, schedule=schedule, date=today).exists():
        raise Conflict("Student already has attendance for this trip.")
    count = Attendance.objects.filter(schedule=schedule, date=today, status__in=["PRESENT", "LATE"]).count()
    if count >= schedule.bus.capacity:
        raise Conflict("The bus is full. Boarding was not recorded.")
    boarded = Attendance.objects.filter(schedule=schedule, date=today, status__in=["PRESENT", "LATE"]).values_list("student_id", flat=True)
    outstanding = Booking.objects.filter(schedule=schedule, booking_date=today, status="CONFIRMED").exclude(student_id__in=boarded)
    if not outstanding.filter(student=student).exists() and count + outstanding.count() >= schedule.bus.capacity:
        raise Conflict("The remaining capacity is reserved for students with confirmed bookings.")
    default_stop = student.student_profile.default_stop_id
    if default_stop and not schedule.route.route_stops.filter(stop_id=default_stop).exists():
        default_stop = None
    try:
        record = Attendance.objects.create(
            student=student,
            bus=schedule.bus,
            schedule=schedule,
            stop_id=stop_id or default_stop,
            date=today,
            qr_hash_token=hashlib.sha256(token.encode()).hexdigest(),
            verified_by_driver=driver,
            synced_from_offline=synced_from_offline,
        )
    except IntegrityError:
        raise Conflict("This pass was already used.")
    Bus.objects.filter(pk=schedule.bus_id).update(current_occupancy=count + 1)
    return record
