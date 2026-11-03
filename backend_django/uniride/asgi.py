"""
UniRide CTMS v2.0 — ASGI Configuration
Supports both HTTP and WebSocket protocols via Django Channels.
"""

import os
from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "uniride.settings")

# Initialize Django before importing routing
django_asgi_app = get_asgi_application()

from telemetry.routing import websocket_urlpatterns  # noqa: E402
from telemetry.middleware import JWTWebSocketMiddleware
from channels.security.websocket import OriginValidator
from django.conf import settings

application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        "websocket": OriginValidator(JWTWebSocketMiddleware(URLRouter(websocket_urlpatterns)), settings.CORS_ALLOWED_ORIGINS),
    }
)
