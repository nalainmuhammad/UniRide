from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from core.models import StudentProfile
from core.permissions import IsAdmin
from .models import Attendance, Booking, Schedule
from .services.manual_attendance import mark_student, mark_driver

class StudentMark(serializers.Serializer):
    student_id=serializers.IntegerField(min_value=1)
    status=serializers.ChoiceField(choices=["PRESENT","LATE","ABSENT","CANCELLED"])

@api_view(["GET"])
@permission_classes([IsAdmin])
def roster(request):
    class Input(serializers.Serializer):
        schedule_id=serializers.IntegerField(min_value=1)
        date=serializers.DateField()
    data=Input(data=request.query_params);data.is_valid(raise_exception=True)
    trip=get_object_or_404(Schedule,pk=data.validated_data["schedule_id"])
    day=data.validated_data["date"]
    booked=Booking.objects.filter(schedule=trip,booking_date=day,status="CONFIRMED").values("student_id")
    profiles=StudentProfile.objects.select_related("user").filter(Q(assigned_bus_id=trip.bus_id,assigned_route_id=trip.route_id)|Q(user_id__in=booked)).filter(user__is_active=True)
    existing={r.student_id:r.status for r in Attendance.objects.filter(schedule=trip,date=day)}
    return Response({"students":[{"id":p.user_id,"name":p.user.get_full_name(),"roll_number":p.roll_number,"status":existing.get(p.user_id,"")} for p in profiles.order_by("roll_number")]})

@api_view(["POST"])
@permission_classes([IsAdmin])
@transaction.atomic
def bulk_students(request):
    class Input(serializers.Serializer):
        schedule_id=serializers.IntegerField(min_value=1)
        date=serializers.DateField()
        records=StudentMark(many=True,allow_empty=False,max_length=200)
    data=Input(data=request.data);data.is_valid(raise_exception=True)
    values=data.validated_data
    if len({r["student_id"] for r in values["records"]})!=len(values["records"]):
        raise serializers.ValidationError("Duplicate student in batch.")
    # Process absences before presences so a full bus can be corrected atomically.
    for row in sorted(values["records"],key=lambda r:r["status"] in ("PRESENT","LATE")):
        mark_student(request.user,row["student_id"],values["schedule_id"],values["date"],row["status"])
    return Response({"updated":len(values["records"])})

@api_view(["POST"])
@permission_classes([IsAdmin])
@transaction.atomic
def bulk_drivers(request):
    class Row(serializers.Serializer):
        schedule_id=serializers.IntegerField(min_value=1)
        status=serializers.ChoiceField(choices=["PRESENT","LATE","ABSENT","LEAVE"])
    class Input(serializers.Serializer):
        date=serializers.DateField()
        records=Row(many=True,allow_empty=False,max_length=200)
    data=Input(data=request.data);data.is_valid(raise_exception=True)
    values=data.validated_data
    if len({r["schedule_id"] for r in values["records"]})!=len(values["records"]):
        raise serializers.ValidationError("Duplicate trip in batch.")
    for row in values["records"]:
        mark_driver(request.user,row["schedule_id"],values["date"],row["status"])
    return Response({"updated":len(values["records"])})

