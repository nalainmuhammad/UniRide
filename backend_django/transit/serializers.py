"""Transit API contracts with validation at the write boundary."""
from django.db.models import Q, Max
from django.utils import timezone
from rest_framework import serializers
from .models import Bus, Route, Stop, RouteStop, Schedule, Attendance, Booking, Waitlist, Feedback, DriverAttendance


class StopSerializer(serializers.ModelSerializer):
    name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    latitude = serializers.FloatField(min_value=-90, max_value=90, required=False, allow_null=True)
    longitude = serializers.FloatField(min_value=-180, max_value=180, required=False, allow_null=True)

    class Meta:
        model = Stop
        fields = "__all__"


class RouteStopSerializer(serializers.ModelSerializer):
    stop = StopSerializer(read_only=True)
    stop_id = serializers.PrimaryKeyRelatedField(queryset=Stop.objects.all(), source="stop")
    class Meta:
        model = RouteStop
        fields = [
            "id", "route", "stop", "stop_id", "shift_direction", "sequence_order",
            "raw_stop_name", "scheduled_time_raw", "scheduled_time",
            "interval_raw", "interval_minutes",
            "distance_from_start_km", "estimated_minutes_from_start",
        ]
        validators = []

    def validate(self, attrs: dict) -> dict:
        route = attrs.get("route", getattr(self.instance, "route", None))
        shift_direction = attrs.get("shift_direction", getattr(self.instance, "shift_direction", "MORNING"))
        sequence = attrs.get("sequence_order", getattr(self.instance, "sequence_order", None))
        if RouteStop.objects.filter(route=route, shift_direction=shift_direction, sequence_order=sequence).exclude(pk=getattr(self.instance, "pk", None)).exists():
            raise serializers.ValidationError("This route and shift already contain that sequence number.")
        return attrs


class RouteSerializer(serializers.ModelSerializer):
    route_stops = RouteStopSerializer(many=True, read_only=True)
    total_distance_km = serializers.FloatField(min_value=0, required=False, allow_null=True)
    estimated_duration_min = serializers.IntegerField(min_value=0, required=False, allow_null=True)
    class Meta:
        model = Route
        fields = "__all__"

    def validate_polyline_coordinates(self, value):
        if not isinstance(value, list) or len(value) > 10000:
            raise serializers.ValidationError("Use a list of at most 10,000 coordinate pairs.")
        for pair in value:
            if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(n, (int, float)) for n in pair) or not -90 <= pair[0] <= 90 or not -180 <= pair[1] <= 180:
                raise serializers.ValidationError("Coordinates must be [latitude, longitude] pairs.")
        return value


class BusSerializer(serializers.ModelSerializer):
    telemetry_source = serializers.CharField(read_only=True, allow_null=True)
    available_seats = serializers.IntegerField(read_only=True)
    capacity = serializers.IntegerField(min_value=1, max_value=100)
    class Meta:
        model = Bus
        fields = "__all__"
        read_only_fields = ["current_occupancy", "current_latitude", "current_longitude", "current_speed", "last_telemetry_at"]

    def validate_capacity(self, value: int) -> int:
        if self.instance and value < self.instance.current_occupancy:
            raise serializers.ValidationError("Capacity cannot be lower than current occupancy.")
        if self.instance:
            booked = Booking.objects.filter(bus=self.instance,status="CONFIRMED",booking_date__gte=timezone.localdate()).aggregate(highest=Max("seat_number"))["highest"] or 0
            assigned = self.instance.students.filter(user__is_active=True,bus_pass_active=True).count()
            if value < max(booked, assigned):
                raise serializers.ValidationError("Capacity cannot be lower than assigned students or existing reserved seat numbers.")

        return value


class ScheduleSerializer(serializers.ModelSerializer):
    bus_details = BusSerializer(source="bus", read_only=True)
    route_name = serializers.CharField(source="route.name", read_only=True)
    route_code = serializers.CharField(source="route.code", read_only=True)
    driver_name = serializers.CharField(source="driver.get_full_name", read_only=True)
    departure_time = serializers.TimeField(required=False, allow_null=True)
    expected_arrival_time = serializers.TimeField(required=False, allow_null=True)
    class Meta:
        model = Schedule
        fields = "__all__"

    def validate(self, attrs: dict) -> dict:
        def get(key):
            return attrs.get(key, getattr(self.instance, key, None))
        driver, bus = get("driver"), get("bus")
        if driver and (not driver.is_driver or not driver.is_active):
            raise serializers.ValidationError({"driver": "Assign an active driver account."})
        days = set((get("operating_days") or "Mon,Tue,Wed,Thu,Fri").split(","))
        if not days or not days <= {"Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"}:
            raise serializers.ValidationError({"operating_days": "Use comma-separated Mon,Tue,Wed,Thu,Fri,Sat,Sun."})
        start, end = get("departure_time"), get("expected_arrival_time")
        if start and end and end <= start:
            raise serializers.ValidationError("Arrival must be later than departure on the same day.")
        if start and end and attrs.get("is_active", getattr(self.instance, "is_active", True)):
            conflicts = Schedule.objects.filter(is_active=True, departure_time__lt=end, expected_arrival_time__gt=start).filter(Q(bus=bus) | Q(driver=driver)).exclude(pk=getattr(self.instance, "pk", None))
            if any(days.intersection(s.operating_days.split(",")) for s in conflicts):
                raise serializers.ValidationError("The bus or driver has an overlapping active schedule.")
        return attrs


class AttendanceSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.get_full_name", read_only=True)
    student_roll = serializers.CharField(source="student.student_profile.roll_number", read_only=True, default="")
    bus_number = serializers.CharField(source="bus.bus_number", read_only=True)
    stop_name = serializers.CharField(source="stop.name", read_only=True, default="")
    shift_type = serializers.CharField(source="schedule.shift_type", read_only=True, default="")
    class Meta:
        model = Attendance
        exclude = ["qr_hash_token"]


class BookingSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.get_full_name", read_only=True)
    bus_number = serializers.CharField(source="bus.bus_number", read_only=True)
    shift_type = serializers.CharField(source="schedule.shift_type", read_only=True, default="")
    class Meta:
        model = Booking
        fields = "__all__"


class WaitlistSerializer(serializers.ModelSerializer):
    class Meta:
        model = Waitlist
        fields = "__all__"


class FeedbackSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.get_full_name", read_only=True)
    class Meta:
        model = Feedback
        fields = "__all__"
        read_only_fields = ["student", "sentiment_score", "sentiment_label", "created_at"]


class DriverAttendanceSerializer(serializers.ModelSerializer):
    driver_name = serializers.CharField(source="driver.get_full_name", read_only=True)
    class Meta:
        model = DriverAttendance
        fields = "__all__"


class QRScanRequestSerializer(serializers.Serializer):
    qr_token = serializers.CharField(max_length=2048)
    schedule_id = serializers.IntegerField(min_value=1)
    stop_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    synced_from_offline = serializers.BooleanField(default=False)


class SeatReservationRequestSerializer(serializers.Serializer):
    schedule_id = serializers.IntegerField(min_value=1)
    booking_date = serializers.DateField()
    preferred_seat = serializers.IntegerField(min_value=1, required=False, allow_null=True)


class TelemetrySerializer(serializers.Serializer):
    latitude = serializers.FloatField(min_value=-90, max_value=90)
    longitude = serializers.FloatField(min_value=-180, max_value=180)
    speed = serializers.FloatField(min_value=0, max_value=200)
    schedule_id = serializers.IntegerField(min_value=1)


class RouteOptimizeRequestSerializer(serializers.Serializer):
    start_stop_id = serializers.IntegerField(min_value=1)
    goal_stop_id = serializers.IntegerField(min_value=1)
    scenario = serializers.ChoiceField(choices=["normal", "busy", "closed_road"], default="normal")
    shift = serializers.ChoiceField(choices=["MORNING", "AFTERNOON", "BOTH"], default="BOTH")
    closed_stop_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)


