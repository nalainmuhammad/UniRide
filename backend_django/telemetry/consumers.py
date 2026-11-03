"""Authenticated WebSocket consumers with bounded messages and publish rates."""
import json
import time
from django.http import Http404
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from rest_framework.exceptions import APIException
from transit.serializers import TelemetrySerializer
from .services import publish_position


class AuthenticatedConsumer(AsyncWebsocketConsumer):
    async def authenticate(self) -> bool:
        self.user = self.scope.get("user")
        if not self.user or not self.user.is_authenticated:
            await self.close(code=4401)
            return False
        return True

    async def receive(self, text_data=None, bytes_data=None):
        if not text_data or len(text_data) > 4096:
            await self.close(code=4400)
            return
        try:
            data = json.loads(text_data)
            if not isinstance(data, dict):
                raise ValueError()
        except (ValueError, TypeError):
            await self.send(text_data=json.dumps({"type": "error", "detail": "Expected a JSON object."}))
            return
        await self.handle_message(data)

    async def handle_message(self, data):
        if data.get("type") == "ping":
            await self.send(text_data=json.dumps({"type": "pong", "client_timestamp": data.get("client_timestamp"), "server_timestamp": time.time()}))


class BusTrackingConsumer(AuthenticatedConsumer):
    async def connect(self):
        if not await self.authenticate():
            return
        self.group_name = f"fleet_route_{self.scope['url_route']['kwargs'].get('route_id', 'all')}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept(subprotocol="uniride")
        await self.send(text_data=json.dumps({"type": "handshake_ack", "protocol": "RFC 6455", "connected_at": time.time()}))

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def fleet_location_update(self, event):
        await self.send(text_data=json.dumps({**event, "type": "bus_location"}))


class DriverTelemetryConsumer(AuthenticatedConsumer):
    async def connect(self):
        if not await self.authenticate():
            return
        if self.user.role not in ("DRIVER", "ADMIN"):
            await self.close(code=4403)
            return
        self.last_publish = 0
        await self.accept(subprotocol="uniride")
        await self.send(text_data=json.dumps({"type": "driver_session_ready"}))

    async def handle_message(self, data):
        if data.get("type") == "ping":
            return await super().handle_message(data)
        if time.monotonic() - self.last_publish < 1:
            return
        serializer = TelemetrySerializer(data=data)
        if not serializer.is_valid():
            await self.send(text_data=json.dumps({"type": "error", "detail": str(serializer.errors)}))
            return
        try:
            bus_id = int(data.get("bus_id", 0))
            await database_sync_to_async(publish_position)(self.user, bus_id, **serializer.validated_data)
            self.last_publish = time.monotonic()
            await self.send(text_data=json.dumps({"type": "position_saved"}))
        except (APIException, ValueError, TypeError, Http404):
            await self.send(text_data=json.dumps({"type": "error", "detail": "Invalid or unauthorized trip telemetry."}))


class NotificationConsumer(AuthenticatedConsumer):
    async def connect(self):
        if not await self.authenticate():
            return
        self.groups_to_join = ["notifications_all", f"notifications_{self.user.role}"]
        for group in self.groups_to_join:
            await self.channel_layer.group_add(group, self.channel_name)
        await self.accept(subprotocol="uniride")

    async def disconnect(self, close_code):
        for group in getattr(self, "groups_to_join", []):
            await self.channel_layer.group_discard(group, self.channel_name)

    async def system_notification(self, event):
        await self.send(text_data=json.dumps({**event, "type": "notification"}))

