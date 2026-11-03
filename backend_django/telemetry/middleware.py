"""JWT in WebSocket subprotocol headers, so credentials stay out of URLs/access logs."""
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, AuthenticationFailed


@database_sync_to_async
def resolve_user(token: str):
    try:
        auth = JWTAuthentication()
        return auth.get_user(auth.get_validated_token(token))
    except (InvalidToken, AuthenticationFailed):
        return AnonymousUser()


class JWTWebSocketMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        scope = dict(scope)
        token = next((p[6:] for p in scope.get("subprotocols", []) if p.startswith("token.")), "")
        scope["user"] = await resolve_user(token) if token else AnonymousUser()
        return await self.app(scope, receive, send)
