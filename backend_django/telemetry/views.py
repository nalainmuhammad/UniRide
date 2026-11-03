"""Administrative protocol laboratory and public fleet polling."""
from rest_framework import permissions, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from core.permissions import IsAdmin
from core.rtm import requirement
from transit.models import Bus
from .protocol_dissector import WebSocketFrameDissector, NetworkTelemetryAnalyzer
analyzer = NetworkTelemetryAnalyzer()

@requirement("FR-035", "RFC 6455 frame laboratory")
@api_view(["POST"])
@permission_classes([IsAdmin])
def dissect_frame_view(request):
    class Input(serializers.Serializer):
        hex_bytes = serializers.CharField(max_length=32768, required=False, allow_blank=True)
        bus_id = serializers.IntegerField(min_value=1, default=1)
        latitude = serializers.FloatField(min_value=-90, max_value=90, default=33.6555)
        longitude = serializers.FloatField(min_value=-180, max_value=180, default=73.0153)
        speed = serializers.FloatField(min_value=0, max_value=200, default=30)
    serializer = Input(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    raw_hex = data.get("hex_bytes")
    if raw_hex:
        try:
            raw = bytes.fromhex(raw_hex.replace(" ", "").replace("0x", ""))
        except ValueError:
            raise ValidationError("Invalid hex byte sequence.")
    else:
        raw = WebSocketFrameDissector.generate_synthetic_gps_frame(data["bus_id"], data["latitude"], data["longitude"], data["speed"])
    result = WebSocketFrameDissector.dissect_frame(raw)
    result.update(raw_frame_hex=raw.hex(), source="USER_PROVIDED_FRAME" if raw_hex else "GENERATED_EXAMPLE")
    return Response(result)

@api_view(["GET"])
@permission_classes([IsAdmin])
def network_metrics_view(request):
    return Response(analyzer.get_metrics())

@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def live_fleet_telemetry_view(request):
    return Response({"buses": list(Bus.objects.filter(is_active=True).values("id", "bus_number", "status",
        "current_latitude", "current_longitude", "current_speed", "current_occupancy", "capacity", "last_telemetry_at"))})

