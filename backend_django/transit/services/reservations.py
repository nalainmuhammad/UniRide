"""Trip/date-scoped reservations with a database lock and uniqueness backstops."""
from datetime import timedelta
from django.db import transaction, IntegrityError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError, PermissionDenied
from transit.models import Booking, Schedule, Waitlist, Attendance
from .boarding import Conflict, validate_service_date


@transaction.atomic
def reserve(student, schedule_id: int, day, preferred_seat=None) -> tuple:
    if not student.is_student or not hasattr(student, "student_profile") or not student.student_profile.bus_pass_active:
        raise PermissionDenied("An active student pass is required.")
    if day < timezone.localdate() or day > timezone.localdate() + timedelta(days=30):
        raise ValidationError("Reservations must be within the next 30 days.")
    schedule = get_object_or_404(Schedule.objects.select_for_update().select_related("bus", "route"), pk=schedule_id)
    validate_service_date(schedule, day)
    existing = Booking.objects.filter(student=student, schedule=schedule, booking_date=day, status="CONFIRMED").first()
    if existing:
        return existing, False
    boardings = Attendance.objects.filter(schedule=schedule, date=day, status__in=["PRESENT", "LATE"])
    if boardings.filter(student=student).exists():
        raise Conflict("You have already boarded this trip.")
    reserved_students = Booking.objects.filter(schedule=schedule, booking_date=day, status="CONFIRMED").values("student_id")
    walk_ins = boardings.exclude(student_id__in=reserved_students).count()
    booked = set(Booking.objects.filter(schedule=schedule, booking_date=day, status="CONFIRMED").values_list("seat_number", flat=True))
    if preferred_seat and not 1 <= preferred_seat <= schedule.bus.capacity:
        raise ValidationError({"preferred_seat": "Seat is outside this bus's capacity."})
    if len(booked) + walk_ins >= schedule.bus.capacity:
        waitlist, _ = Waitlist.objects.get_or_create(student=student, bus=schedule.bus, schedule=schedule, booking_date=day, is_allocated=False)
        return waitlist, False
    if preferred_seat in booked:
        raise Conflict("That seat has already been reserved. Please choose another seat.")
    seat = preferred_seat or next(i for i in range(1, schedule.bus.capacity + 1) if i not in booked)
    try:
        booking = Booking.objects.create(student=student, bus=schedule.bus, route=schedule.route, schedule=schedule,
            booking_date=day, seat_number=seat)
    except IntegrityError:
        raise Conflict("The seat was reserved by another request. Refresh availability.")
    Waitlist.objects.filter(student=student, schedule=schedule, booking_date=day, is_allocated=False).update(is_allocated=True)
    return booking, True


@transaction.atomic
def cancel(booking_id: int, user) -> Booking:
    # All operations take the schedule lock before changing booking state.
    record = get_object_or_404(Booking, pk=booking_id)
    if record.student_id != user.id and not user.is_fleet_admin:
        raise PermissionDenied("This reservation belongs to another student.")
    if not record.schedule_id:
        raise ValidationError("This legacy reservation needs a trip assignment by the transport office.")
    schedule = Schedule.objects.select_for_update().get(pk=record.schedule_id)
    record.refresh_from_db()
    if record.status != "CONFIRMED":
        return record
    if Attendance.objects.filter(schedule=schedule, student=record.student, date=record.booking_date, status__in=["PRESENT", "LATE"]).exists():
        raise Conflict("A reservation cannot be cancelled after boarding.")
    record.status = "CANCELLED"
    record.save(update_fields=["status"])
    candidate = Waitlist.objects.filter(schedule=schedule, booking_date=record.booking_date, is_allocated=False, student__is_active=True,
        student__student_profile__bus_pass_active=True).order_by("-priority_score", "created_at", "id").first()
    if candidate and record.booking_date >= timezone.localdate():
        Booking.objects.create(student=candidate.student, bus=record.bus, route=record.route, schedule=schedule,
            booking_date=record.booking_date, seat_number=record.seat_number)
        candidate.is_allocated = True
        candidate.save(update_fields=["is_allocated"])
    return record
