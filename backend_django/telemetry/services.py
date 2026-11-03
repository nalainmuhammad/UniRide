"""Shared HTTP/WebSocket telemetry authorization and persistence."""
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from transit.models import Bus, Schedule, GpsTelemetryLog
from transit.services.boarding import require_driver


def publish_position(user, bus_id: int, latitude: float, longitude: float, speed: float, schedule_id: int, source: str = "DRIVER") -> dict:
    schedule = get_object_or_404(Schedule, pk=schedule_id, bus_id=bus_id, is_active=True)
    require_driver(user, schedule)
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180 and 0 <= speed <= 200):
        raise ValidationError("Telemetry coordinates or speed are outside supported bounds.")
    now = timezone.now()
    Bus.objects.filter(pk=bus_id).update(current_latitude=latitude, current_longitude=longitude, current_speed=speed, status="EN_ROUTE", last_telemetry_at=now)
    GpsTelemetryLog.objects.create(bus_id=bus_id, route_id=schedule.route_id, latitude=latitude, longitude=longitude, speed=speed, recorded_at=now, source=source)
    event = {"type": "fleet_location_update", "bus_id": bus_id, "latitude": latitude, "longitude": longitude, "speed": speed, "timestamp": now.isoformat(), "source": source}
    layer = get_channel_layer()
    for group in ("fleet_route_all", f"fleet_route_{schedule.route_id}"):
        async_to_sync(layer.group_send)(group, event)
    return event
