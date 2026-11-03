"""Validated, role-scoped analytics based on stored records."""
from datetime import date, timedelta
from django.db.models import Count, Q, Avg, Min, Max
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from core.models import User, StudentProfile, IncidentAlert
from core.permissions import IsAdmin
from transit.models import Bus, Route, Attendance, Feedback, GpsTelemetryLog, Booking, Schedule, ServiceDay
from .attendance_predictor import predictor
from .trajectory_analyzer import analyzer
from .sentiment_engine import nlp_engine
from .digital_twin_sim import digital_twin
from .causal_engine import causal_engine


@api_view(["GET"])
@permission_classes([IsAdmin])
def demand_forecast_view(request):
    class Input(serializers.Serializer):
        route_id = serializers.IntegerField(min_value=1)
        date = serializers.DateField(required=False)
    serializer = Input(data=request.query_params)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    get_object_or_404(Route, pk=data["route_id"])
    target = data.get("date", timezone.localdate() + timedelta(days=1))
    if target <= (Attendance.objects.aggregate(last=Max("date"))["last"] or date.min):
        raise ValidationError("Forecast date must be after the last historical observation.")
    return Response(predictor.predict_route_demand(data["route_id"], target))


@api_view(["GET"])
@permission_classes([IsAdmin])
def student_risk_view(request):
    return Response(predictor.student_risks())


@api_view(["GET"])
@permission_classes([IsAdmin])
def bottlenecks_view(request):
    query = GpsTelemetryLog.objects.all()
    if request.query_params.get("route_id"):
        try:
            route_id = int(request.query_params["route_id"])
        except ValueError:
            raise ValidationError("Route ID must be an integer.")
        query = query.filter(route_id=route_id)
    points = list(query.values("latitude", "longitude", "speed", "source")[:5000])
    return Response({"bottlenecks": analyzer.discover_bottlenecks(points), "sample_count": len(points), "synthetic_samples": sum(p["source"] == "SYNTHETIC" for p in points),
        "method": "DBSCAN, haversine distance, 250 metre radius, minimum 5 low-speed observations."})


@api_view(["GET", "POST"])
@permission_classes([IsAdmin])
def sentiment_analysis_view(request):
    if request.method == "GET":
        records = list(Feedback.objects.values("sentiment_score", "sentiment_label", "comment", "rating"))
        return Response({"summary": nlp_engine.generate_fleet_sentiment_summary(records), "topics": [
            {"comment": r["comment"], **nlp_engine.analyze_feedback(r["comment"], r["rating"])} for r in records[:30]],
            "topic_model": nlp_engine.discover_topics([r["comment"] for r in records]), "method": "VADER with transport lexicon and ratings; fitted LDA topics. No transformer accuracy is claimed."})
    class Input(serializers.Serializer):
        comment = serializers.CharField(max_length=4000)
        rating = serializers.IntegerField(min_value=1, max_value=5)
    serializer = Input(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(nlp_engine.analyze_feedback(serializer.validated_data["comment"], serializer.validated_data["rating"]))


@api_view(["POST"])
@permission_classes([IsAdmin])
def digital_twin_simulate_view(request):
    class Input(serializers.Serializer):
        num_buses = serializers.IntegerField(min_value=1, max_value=100, default=12)
        arrival_rate = serializers.IntegerField(min_value=0, max_value=10000, default=450)
        traffic_factor = serializers.FloatField(min_value=.2, max_value=5, default=1)
        rain = serializers.BooleanField(default=False)
    serializer = Input(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    return Response(digital_twin.run_scenario(num_buses=data["num_buses"], passenger_arrival_rate_per_hour=data["arrival_rate"],
        traffic_congestion_factor=data["traffic_factor"], rain_disruption=data["rain"]))


@api_view(["POST"])
@permission_classes([IsAdmin])
def causal_root_cause_view(request):
    class Input(serializers.Serializer):
        weather = serializers.ChoiceField(choices=["CLEAR", "RAIN", "STORM", "FOG"], default="CLEAR")
        rush_hour = serializers.BooleanField(default=False)
        road_block = serializers.BooleanField(default=False)
    serializer = Input(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = causal_engine.query_causal_effect(**serializer.validated_data)
    result["source"] = "ASSUMPTION_BASED_STRUCTURAL_MODEL"
    result["limitations"] = "Illustrates interventions on a specified causal graph. Conditional probabilities are scenario assumptions, not causal effects identified from observational records."
    return Response(result)


@api_view(["GET"])
def dashboard_summary_view(request):
    user = request.user
    qs = Attendance.objects.all()
    if user.is_student:
        qs = qs.filter(student=user)
    elif user.is_driver:
        qs = qs.filter(schedule__driver=user)
    aggregate = qs.aggregate(total=Count("id"), boarded=Count("id", filter=Q(status__in=["PRESENT", "LATE"])),
        absent=Count("id", filter=Q(status="ABSENT")), late=Count("id", filter=Q(status="LATE")), first_date=Min("date"), last_date=Max("date"))
    total = aggregate["total"]
    daily = list(qs.values("date").annotate(boarded=Count("id", filter=Q(status__in=["PRESENT", "LATE"])), absent=Count("id", filter=Q(status="ABSENT"))).order_by("-date")[:31])
    counts = {"attendance_records": total, "boardings": aggregate["boarded"], "attendance_rate": round(100 * aggregate["boarded"] / total, 1) if total else 0,
        "today_boardings": qs.filter(date=timezone.localdate(), status__in=["PRESENT", "LATE"]).count(),
        "active_bookings": Booking.objects.filter(student=user, status="CONFIRMED").count()}
    if user.is_fleet_admin:
        counts.update(students=User.objects.filter(role="STUDENT", is_active=True).count(), drivers=User.objects.filter(role="DRIVER", is_active=True).count(),
            buses=Bus.objects.filter(is_active=True).count(), routes=Route.objects.filter(is_active=True).count(),
            open_incidents=IncidentAlert.objects.filter(is_resolved=False).count())
    return Response({"counts": counts, "attendance": aggregate, "daily": list(reversed(daily)),
        "dataset": {"synthetic_students": StudentProfile.objects.filter(is_synthetic=True).count(), "synthetic_attendance": qs.filter(is_synthetic=True).count(),
            "calendar_days": ServiceDay.objects.filter(is_synthetic=True).count(), "label": "Synthetic demonstration records are explicitly marked."},
        "recent_feedback": list(Feedback.objects.filter(Q(student=user) if not user.is_fleet_admin else Q()).values("rating", "comment", "sentiment_label")[:5])})

