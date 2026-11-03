"""Administrator algorithm workflows using database snapshots."""
from asgiref.sync import async_to_sync
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from core.permissions import IsAdmin
from core.models import StudentProfile
from dsa_client.client import dsa_client
from .models import Bus, Route


@api_view(["POST"])
@permission_classes([IsAdmin])
def balance_allocations(request):
    class Input(serializers.Serializer):
        route_id = serializers.IntegerField(min_value=1)
    serializer = Input(data=request.data)
    serializer.is_valid(raise_exception=True)
    with transaction.atomic():
        route = get_object_or_404(Route.objects.select_for_update(), pk=serializer.validated_data["route_id"])
        buses = list(Bus.objects.select_for_update().filter(pk__in=route.schedules.filter(is_active=True).values("bus_id"), is_active=True).exclude(status="MAINTENANCE"))
        profiles = list(StudentProfile.objects.select_for_update().filter(assigned_route=route, assigned_bus__isnull=True, user__is_active=True))
        snapshots = [{"busId": b.id, "capacity": max(0, b.capacity - b.students.filter(user__is_active=True).count())} for b in buses]
        result = async_to_sync(dsa_client.allocate_seats)(snapshots, [{"studentId": p.user_id} for p in profiles])
        assignments = {a["studentId"]: a["busId"] for a in result["assignments"]}
        for profile in profiles:
            if profile.user_id in assignments:
                profile.assigned_bus_id = assignments[profile.user_id]
        StudentProfile.objects.bulk_update(profiles, ["assigned_bus"], batch_size=500)
    return Response({**result, "assigned_count": len(assignments), "detail": "Assigned currently unallocated students on this route; existing assignments were retained."})


@api_view(["POST"])
@permission_classes([IsAdmin])
def evolve_schedule(request):
    class Input(serializers.Serializer):
        route_id = serializers.IntegerField(min_value=1)
        generations = serializers.IntegerField(min_value=1, max_value=300, default=100)
    serializer = Input(data=request.data)
    serializer.is_valid(raise_exception=True)
    route = get_object_or_404(Route.objects.prefetch_related("route_stops__stop"), pk=serializer.validated_data["route_id"])
    stops = [{"id": p.stop_id, "name": p.stop.name, "latitude": p.stop.latitude, "longitude": p.stop.longitude} for p in route.route_stops.all()]
    if len(stops) < 2:
        raise serializers.ValidationError("At least two route stops are needed.")
    result = async_to_sync(dsa_client.evolve)(stops, serializer.validated_data["generations"])
    return Response({**result, "note": "Candidate stop order using geographic distance. This does not alter the timetable or account for road restrictions and time windows."})
