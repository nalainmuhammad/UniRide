"""Public fleet location polling endpoint."""
from rest_framework import permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from core.rtm import requirement
from transit.models import Bus


@requirement("CN-POLL", "Public live fleet location polling without caching stale private records")
@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def live_fleet_telemetry_view(request):
    response = Response({
        "buses": list(
            Bus.objects.filter(is_active=True).values(
                "id",
                "bus_number",
                "status",
                "current_latitude",
                "current_longitude",
                "current_speed",
                "current_occupancy",
                "capacity",
                "last_telemetry_at",
            )
        )
    })
    response["Cache-Control"] = "no-store"
    return response
