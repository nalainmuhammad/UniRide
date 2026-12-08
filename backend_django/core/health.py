from django.db import connection
from django.core.cache import cache
from django.http import JsonResponse
from core.rtm import requirement


@requirement("SE-REC", "Health check reports 503 when database or cache is unavailable")
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        cache.set("healthcheck", "ok", 10)
        if cache.get("healthcheck") != "ok":
            raise RuntimeError("Cache unavailable")
        return JsonResponse({"status": "healthy"})
    except Exception:
        return JsonResponse({"status": "unavailable"}, status=503)

