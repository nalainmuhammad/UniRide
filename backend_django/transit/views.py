"""Persistent transport operations. Mutations enforce roles and ownership."""
from datetime import date
from django.db import transaction
from django.db.models import OuterRef, Subquery
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, viewsets, filters, serializers
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from asgiref.sync import async_to_sync
from core.permissions import AdminWritePublicRead, IsAdmin, IsDriverOrAdmin, IsStudent
from core.rtm import requirement
from dsa_client.client import dsa_client
from .models import Bus, Route, Stop, RouteStop, Schedule, Attendance, Booking, Waitlist, Feedback, DriverAttendance, GpsTelemetryLog
from .serializers import (
    BusSerializer, RouteSerializer, StopSerializer, RouteStopSerializer, ScheduleSerializer,
    AttendanceSerializer, BookingSerializer, WaitlistSerializer, FeedbackSerializer, DriverAttendanceSerializer,
    QRScanRequestSerializer, SeatReservationRequestSerializer, RouteOptimizeRequestSerializer, TelemetrySerializer,
)
from .services.boarding import issue_pass, precheck_pass, check_in, require_driver, validate_service_date
from .services.reservations import reserve, cancel


@requirement("CN-B", "Public edge Cache-Control headers on route and stop lookup endpoints")
class PublicEdgeCacheMixin:
    """Apply public edge caching only to non-personal read endpoints; never cache private data."""

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        if request.method in ("GET", "HEAD") and response.status_code == 200 and request.query_params.get("mine") != "true":
            response["Cache-Control"] = "public, max-age=300"
        else:
            response["Cache-Control"] = "private, no-store"
        return response


@requirement("CN-B", "Explicit private no-store Cache-Control on passenger and staff records")
class PrivateNoCacheMixin:
    """Explicitly prevent edge/proxy caching of private passenger and staff records."""

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response["Cache-Control"] = "private, no-store"
        return response


class ArchiveViewSet(viewsets.ModelViewSet):
    permission_classes = [AdminWritePublicRead]
    filter_backends = [filters.SearchFilter]

    def perform_destroy(self, instance) -> None:
        instance.is_active = False
        instance.save(update_fields=["is_active"])


class StopViewSet(PublicEdgeCacheMixin, ArchiveViewSet):
    queryset = Stop.objects.all().order_by("name")
    serializer_class = StopSerializer
    search_fields = ["name", "code"]


class RouteViewSet(PublicEdgeCacheMixin, ArchiveViewSet):
    queryset = Route.objects.all().prefetch_related("route_stops__stop").order_by("sort_order", "code")
    serializer_class = RouteSerializer
    search_fields = ["name", "code", "origin", "destination"]


class RouteStopViewSet(PublicEdgeCacheMixin, viewsets.ModelViewSet):
    queryset = RouteStop.objects.select_related("route", "stop")
    serializer_class = RouteStopSerializer
    permission_classes = [AdminWritePublicRead]

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(route_id=self.request.query_params["route"]) if self.request.query_params.get("route") else qs


class BusViewSet(ArchiveViewSet):
    queryset = Bus.objects.annotate(
        telemetry_source=Subquery(GpsTelemetryLog.objects.filter(bus_id=OuterRef("pk")).order_by("-recorded_at").values("source")[:1])
    )
    serializer_class = BusSerializer
    search_fields = ["bus_number", "registration_plate", "model_name"]

    @action(detail=True, methods=["post"], permission_classes=[IsDriverOrAdmin])
    def update_telemetry(self, request, pk=None):
        serializer = TelemetrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from telemetry.services import publish_position
        result = publish_position(request.user, int(pk), **serializer.validated_data)
        return Response(result)


class ScheduleViewSet(PublicEdgeCacheMixin, ArchiveViewSet):
    queryset = Schedule.objects.select_related("bus", "route", "driver").order_by("route__sort_order", "shift_type", "departure_time", "id")
    serializer_class = ScheduleSerializer
    search_fields = ["route__name", "route__code", "bus__bus_number", "shift_type"]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if self.request.query_params.get("mine") == "true" and user.is_authenticated:
            if user.is_driver:
                queryset = queryset.filter(driver=user)
            elif user.is_student:
                queryset = queryset.filter(route_id=user.student_profile.assigned_route_id)
        if self.request.query_params.get("route"):
            queryset = queryset.filter(route_id=self.request.query_params["route"])
        return queryset

    @action(detail=True, methods=["get"])
    def seats(self, request, pk=None):
        try:
            day = date.fromisoformat(request.query_params.get("date", timezone.localdate().isoformat()))
        except ValueError:
            raise ValidationError("Use an ISO date (YYYY-MM-DD).")
        schedule = self.get_object()
        booked = list(Booking.objects.filter(schedule=schedule, booking_date=day, status="CONFIRMED").values_list("seat_number", flat=True))
        response = Response({"schedule_id": schedule.id, "capacity": schedule.bus.capacity, "booked_seats": booked, "available": schedule.bus.capacity - len(booked)})
        response["Cache-Control"] = "private, no-store"
        return response


class BookingViewSet(PrivateNoCacheMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = BookingSerializer

    def get_queryset(self):
        queryset = Booking.objects.select_related("bus", "student", "route", "schedule")
        return queryset if self.request.user.is_fleet_admin else queryset.filter(student=self.request.user)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        self.get_object()
        return Response(self.get_serializer(cancel(int(pk), request.user)).data)


class WaitlistViewSet(PrivateNoCacheMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = WaitlistSerializer

    def get_queryset(self):
        qs = Waitlist.objects.filter(is_allocated=False).select_related("student", "bus", "schedule")
        return qs if self.request.user.is_fleet_admin else qs.filter(student=self.request.user)

    @action(detail=True, methods=["post"])
    def leave(self, request, pk=None):
        record = self.get_object()
        record.is_allocated = True
        record.save(update_fields=["is_allocated"])
        return Response({"detail": "Removed from the waitlist."})


class FeedbackViewSet(PrivateNoCacheMixin, viewsets.ModelViewSet):
    serializer_class = FeedbackSerializer
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        qs = Feedback.objects.select_related("student", "bus", "route")
        return qs if self.request.user.is_fleet_admin else qs.filter(student=self.request.user)

    @requirement("IDS-C", "Score feedback sentiment with VADER and tag keyword topics")
    def perform_create(self, serializer) -> None:
        if not self.request.user.is_student:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only students can submit trip feedback.")
        from ids_analytics.sentiment_engine import nlp_engine
        analysis = nlp_engine.analyze_feedback(serializer.validated_data.get("comment", ""), serializer.validated_data["rating"])
        serializer.save(student=self.request.user, sentiment_score=analysis["sentiment_score"], sentiment_label=analysis["sentiment_label"])


def filter_date_range(queryset, params):
    """Apply validated YYYY-MM-DD 'from' and 'to' query filters to a date-scoped queryset."""
    for key, lookup in (("from", "date__gte"), ("to", "date__lte")):
        raw = params.get(key)
        if raw:
            try:
                value = date.fromisoformat(raw)
            except ValueError:
                raise ValidationError("Date filters must use YYYY-MM-DD.")
            queryset = queryset.filter(**{lookup: value})
    return queryset


class AttendanceViewSet(PrivateNoCacheMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = AttendanceSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["student__first_name", "student__last_name", "student__student_profile__roll_number", "bus__bus_number"]

    def get_queryset(self):
        qs = Attendance.objects.select_related("student__student_profile", "bus", "stop", "schedule").order_by("-date", "-id")
        user = self.request.user
        if user.is_student:
            qs = qs.filter(student=user)
        elif user.is_driver:
            qs = qs.filter(schedule__driver=user)
        qs = filter_date_range(qs, self.request.query_params)
        if self.request.query_params.get("status"):
            qs = qs.filter(status=self.request.query_params["status"])
        return qs


class DriverAttendanceViewSet(PrivateNoCacheMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = DriverAttendanceSerializer
    permission_classes = [IsDriverOrAdmin]

    def get_queryset(self):
        qs = DriverAttendance.objects.select_related("driver", "schedule")
        return qs if self.request.user.is_fleet_admin else qs.filter(driver=self.request.user)


@requirement("CORE-PASS", "Issue expiring signed QR boarding pass")
@api_view(["GET"])
@permission_classes([IsStudent])
def boarding_pass(request):
    try:
        schedule_id = int(request.query_params.get("schedule_id", ""))
    except ValueError:
        raise ValidationError({"schedule_id": "Choose a scheduled trip."})
    schedule = get_object_or_404(Schedule.objects.select_related("bus", "route"), pk=schedule_id)
    response = Response(issue_pass(request.user, schedule))
    response["Cache-Control"] = "private, no-store"
    return response


@requirement("DSA-D", "Bloom filter pass pre-screening prior to server verification")
@api_view(["POST"])
@permission_classes([IsDriverOrAdmin])
def pass_precheck(request):
    serializer = QRScanRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    schedule = get_object_or_404(Schedule.objects.select_related("bus", "route"), pk=data["schedule_id"])
    require_driver(request.user, schedule)
    response = Response(precheck_pass(data["qr_token"], data["schedule_id"]))
    response["Cache-Control"] = "private, no-store"
    return response


@requirement("CORE-BOARD", "Verify QR pass, enforce capacity/duplicates, and record boarding")
@api_view(["POST"])
@permission_classes([IsDriverOrAdmin])
def verify_and_checkin_attendance(request):
    serializer = QRScanRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    record = check_in(
        request.user,
        data["qr_token"],
        data["schedule_id"],
        data.get("stop_id"),
        synced_from_offline=data.get("synced_from_offline", False),
    )
    response = Response(
        {"success": True, "message": f"Boarding recorded for {record.student.get_full_name()}.", "attendance": AttendanceSerializer(record).data},
        status=201,
    )
    response["Cache-Control"] = "private, no-store"
    return response


@api_view(["POST"])
@permission_classes([IsAdmin])
def manual_attendance(request):
    class Input(serializers.Serializer):
        student_id = serializers.IntegerField(min_value=1)
        schedule_id = serializers.IntegerField(min_value=1)
        date = serializers.DateField()
        status = serializers.ChoiceField(choices=["PRESENT", "LATE", "ABSENT", "CANCELLED"])
    payload = Input(data=request.data)
    payload.is_valid(raise_exception=True)
    data = payload.validated_data
    from .services.manual_attendance import mark_student
    record = mark_student(request.user, **data)
    return Response(AttendanceSerializer(record).data)


@api_view(["POST"])
@permission_classes([IsDriverOrAdmin])
def driver_shift(request):
    class Input(serializers.Serializer):
        schedule_id = serializers.IntegerField(min_value=1)
        action = serializers.ChoiceField(choices=["check_in", "check_out"])
    serializer = Input(data=request.data)
    serializer.is_valid(raise_exception=True)
    with transaction.atomic():
        schedule = get_object_or_404(Schedule.objects.select_for_update().select_related("bus"), pk=serializer.validated_data["schedule_id"])
        require_driver(request.user, schedule)
        validate_service_date(schedule, timezone.localdate())
        record = DriverAttendance.objects.filter(driver=schedule.driver, schedule=schedule, date=timezone.localdate()).first()
        if serializer.validated_data["action"] == "check_in":
            if not record or record.status in ("ABSENT", "LEAVE"):
                record, _ = DriverAttendance.objects.update_or_create(
                    driver=schedule.driver,
                    schedule=schedule,
                    date=timezone.localdate(),
                    defaults={"status": "PRESENT", "check_in_time": timezone.now(), "verification_method": "DRIVER", "marked_by": request.user},
                )
                Bus.objects.filter(pk=schedule.bus_id).update(status="EN_ROUTE", current_occupancy=0)
        else:
            if not record:
                raise ValidationError("Check in before ending the shift.")
            if not record.check_out_time:
                record.check_out_time = timezone.now()
                record.save(update_fields=["check_out_time"])
                Bus.objects.filter(pk=schedule.bus_id).update(status="INACTIVE", current_occupancy=0, current_speed=0)
                Booking.objects.filter(schedule=schedule, booking_date=timezone.localdate(), status="CONFIRMED").update(status="COMPLETED")
    return Response(DriverAttendanceSerializer(record).data)


@requirement("CORE-RESERVE", "Transactional seat reservation and waitlist enrollment")
@api_view(["POST"])
@permission_classes([IsStudent])
def reserve_seat(request):
    serializer = SeatReservationRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    record, created = reserve(request.user, data["schedule_id"], data["booking_date"], data.get("preferred_seat"))
    if isinstance(record, Waitlist):
        return Response({"status": "WAITLISTED", "message": "Trip is full. You are on its waitlist.", "waitlist_id": record.id})
    return Response({"status": "CONFIRMED", "message": f"Seat {record.seat_number} reserved.", "booking": BookingSerializer(record).data}, status=201 if created else 200)


@requirement("DSA-B", "K-D tree nearest-stop matching on stops with verified coordinates")
@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def nearest_stops_kdtree(request):
    class Input(serializers.Serializer):
        lat = serializers.FloatField(min_value=-90, max_value=90)
        lng = serializers.FloatField(min_value=-180, max_value=180)
        k = serializers.IntegerField(min_value=1, max_value=20, default=3)
    serializer = Input(data=request.query_params)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    stops = list(
        Stop.objects.filter(is_active=True, latitude__isnull=False, longitude__isnull=False)
        .values("id", "name", "latitude", "longitude")
    )
    if not stops:
        return Response({
            "nearestStops": [],
            "kdtreeTimeMs": None,
            "linearScanTimeMs": None,
            "stopCount": 0,
            "fallbackUsed": False,
            "status": "UNAVAILABLE_NO_COORDINATES",
            "detail": "Nearest-stop spatial search requires verified stop coordinates (currently awaiting review/approval).",
        })
    return Response(async_to_sync(dsa_client.find_nearest_stop)(data["lat"], data["lng"], stops, data["k"]))


@requirement("DSA-C", "Trie prefix suggestions and BK-tree fuzzy stop search")
@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def autocomplete_stops_trie(request):
    query = request.query_params.get("q", "").strip()[:100]
    if not query:
        return Response({"suggestions": [], "isFuzzyMatch": False, "algorithmUsed": "Trie"})
    words = list(Stop.objects.filter(is_active=True).exclude(name="").values_list("name", flat=True).distinct())
    return Response(async_to_sync(dsa_client.autocomplete_stop)(query, words))


@requirement("DSA-A", "Weighted graph shortest path comparing Dijkstra and A*")
@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def optimize_route_graph(request):
    serializer = RouteOptimizeRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    from .services.graph import graph_snapshot
    data = serializer.validated_data
    nodes, edges, meta = graph_snapshot(
        scenario=data.get("scenario", "normal"),
        closed_stop_id=data.get("closed_stop_id"),
        shift=data.get("shift", "BOTH"),
        return_meta=True,
    )
    ids = {node["id"] for node in nodes}
    if data["start_stop_id"] not in ids or data["goal_stop_id"] not in ids:
        raise ValidationError("Choose active connected stops for the selected shift.")
    result = async_to_sync(dsa_client.optimize_route)(
        data["start_stop_id"],
        data["goal_stop_id"],
        nodes=nodes,
        edges=edges,
        weight_unit=meta["weight_unit"],
    )
    return Response({
        **result,
        "scenario": data.get("scenario", "normal"),
        "shift": data.get("shift", "BOTH"),
        "skippedEdgesCount": meta["skipped_edges_count"],
        "skippedEdgesSample": meta["skipped_edges_sample"],
    })
