"""Audited manual correction and bulk attendance shared by administrator endpoints."""
from datetime import datetime, time
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from core.models import User
from transit.models import Attendance, Schedule, DriverAttendance, ServiceDay, Bus
from .boarding import Conflict

def validate_day(schedule, day):
    if day > timezone.localdate():
        raise ValidationError("Cannot mark future attendance.")
    weekday=("Mon","Tue","Wed","Thu","Fri","Sat","Sun")[day.weekday()]
    if weekday not in schedule.operating_days.split(",") or ServiceDay.objects.filter(date=day,is_operating_day=False).exists():
        raise ValidationError("The selected date is not an operating day.")

@transaction.atomic
def mark_student(admin, student_id, schedule_id, date, status):
    schedule=get_object_or_404(Schedule.objects.select_for_update().select_related("bus"),pk=schedule_id)
    validate_day(schedule,date)
    student=get_object_or_404(User.objects.select_related("student_profile"),pk=student_id,role="STUDENT")
    if not hasattr(student,"student_profile"):
        raise ValidationError("The student needs a transport profile.")
    if status in ("PRESENT","LATE"):
        occupied=Attendance.objects.filter(schedule=schedule,date=date,status__in=["PRESENT","LATE"]).exclude(student=student).count()
        if occupied>=schedule.bus.capacity:
            raise Conflict("This correction would exceed the trip's seating capacity.")
    moment=timezone.make_aware(datetime.combine(date,schedule.departure_time or time(7,45))) if status in ("PRESENT","LATE") else None
    record,_=Attendance.objects.update_or_create(student=student,schedule=schedule,date=date,
        defaults={"bus":schedule.bus,"status":status,"verification_method":"MANUAL",
            "boarded_at":moment,"verified_by_driver":admin})
    if date==timezone.localdate():
        Bus.objects.filter(pk=schedule.bus_id).update(current_occupancy=Attendance.objects.filter(schedule=schedule,date=date,status__in=["PRESENT","LATE"]).count())
    return record

@transaction.atomic
def mark_driver(admin, schedule_id, date, status):
    schedule=get_object_or_404(Schedule.objects.select_for_update(),pk=schedule_id)
    validate_day(schedule,date)
    moment=timezone.make_aware(datetime.combine(date,schedule.departure_time or time(7,45))) if status in ("PRESENT","LATE") else None
    record,_=DriverAttendance.objects.update_or_create(driver_id=schedule.driver_id,schedule=schedule,date=date,
        defaults={"status":status,"check_in_time":moment,"check_out_time":None,"verification_method":"MANUAL","marked_by":admin})
    return record

