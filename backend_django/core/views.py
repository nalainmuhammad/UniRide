"""Account management and role-scoped communications."""
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django.db import transaction
from rest_framework import generics, permissions, viewsets, filters
from rest_framework.decorators import api_view, action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from .models import Notification, IncidentAlert
from .permissions import IsAdmin, IsDriverOrAdmin
from .rtm import requirement
from .serializers import (CustomTokenObtainPairSerializer, RegisterSerializer, UserSerializer,
    StudentProfileSerializer, DriverProfileSerializer, NotificationSerializer, IncidentAlertSerializer, AdminUserSerializer)

User = get_user_model()


def broadcast_notification(notification: Notification) -> None:
    group = "notifications_all" if notification.target_role == "ALL" else f"notifications_{notification.target_role}"
    async_to_sync(get_channel_layer().group_send)(group, {
        "type": "system_notification", "title": notification.title, "message": notification.message,
        "is_emergency": notification.is_emergency_broadcast, "created_at": notification.created_at.isoformat(),
    })


@requirement("CN-A", "JWT login and role-based authentication")
class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


@requirement("CORE-AUTH", "Student registration with unique roll number")
class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


@api_view(["POST"])
def logout_view(request):
    token = request.data.get("refresh")
    if token:
        try:
            refresh = RefreshToken(token)
            if str(refresh["user_id"]) != str(request.user.id):
                raise PermissionDenied("This session belongs to another user.")
            refresh.blacklist()
        except TokenError:
            raise ValidationError("Invalid refresh token.")
    return Response({"detail": "Signed out."})


@requirement("CORE-PROFILE", "Authenticated profile view and atomic updates")
@api_view(["GET", "PATCH"])
@transaction.atomic
def profile_view(request):
    user = request.user
    if request.method == "PATCH":
        serializer = UserSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        if user.is_student and "student_profile" in request.data:
            if not isinstance(request.data["student_profile"], dict):
                raise ValidationError("student_profile must be an object.")
            allowed = {k: v for k, v in request.data["student_profile"].items() if k in ("address", "emergency_contact", "department", "semester")}
            profile = StudentProfileSerializer(user.student_profile, data=allowed, partial=True)
            profile.is_valid(raise_exception=True)
            profile.save()
    data = UserSerializer(user).data
    if user.is_student and hasattr(user, "student_profile"):
        data["student_profile"] = StudentProfileSerializer(user.student_profile).data
    if user.is_driver and hasattr(user, "driver_profile"):
        data["driver_profile"] = DriverProfileSerializer(user.driver_profile).data
    response = Response(data)
    response["Cache-Control"] = "private, no-store"
    return response


class UserViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]
    serializer_class = AdminUserSerializer
    queryset = User.objects.select_related("student_profile__assigned_route", "student_profile__assigned_bus", "student_profile__default_stop", "driver_profile__assigned_bus").order_by("id")
    filter_backends = [filters.SearchFilter]
    search_fields = ["username", "first_name", "last_name", "email", "student_profile__roll_number"]

    def get_queryset(self):
        queryset = super().get_queryset()
        role = self.request.query_params.get("role")
        return queryset.filter(role=role) if role else queryset

    def perform_destroy(self, instance) -> None:
        if instance.pk == self.request.user.pk:
            raise ValidationError("You cannot deactivate your own account.")
        instance.is_active = False
        instance.save(update_fields=["is_active"])

    def perform_update(self, serializer) -> None:
        if serializer.instance.pk == self.request.user.pk and serializer.validated_data.get("is_active") is False:
            raise ValidationError("You cannot deactivate your own account.")
        serializer.save()

    @action(detail=True, methods=["patch"])
    def profile(self, request, pk=None):
        user = self.get_object()
        if user.is_student:
            serializer = StudentProfileSerializer(user.student_profile, data=request.data, partial=True)
        elif user.is_driver:
            serializer = DriverProfileSerializer(user.driver_profile, data=request.data, partial=True)
        else:
            raise ValidationError("Administrators do not have a transport profile.")
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class NotificationListView(generics.ListCreateAPIView):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        queryset = Notification.objects.prefetch_related("read_by")
        return queryset if self.request.user.is_fleet_admin else queryset.filter(target_role__in=["ALL", self.request.user.role])

    def perform_create(self, serializer) -> None:
        if not self.request.user.is_fleet_admin:
            raise PermissionDenied("Only administrators can publish notifications.")
        broadcast_notification(serializer.save())


@api_view(["POST"])
def mark_notification_read(request, pk: int):
    queryset = Notification.objects.all()
    if not request.user.is_fleet_admin:
        queryset = queryset.filter(target_role__in=["ALL", request.user.role])
    notification = get_object_or_404(queryset, pk=pk)
    notification.read_by.add(request.user)
    return Response({"detail": "Marked as read."})


class IncidentAlertListCreateView(generics.ListCreateAPIView):
    serializer_class = IncidentAlertSerializer
    permission_classes = [IsDriverOrAdmin]

    def get_queryset(self):
        queryset = IncidentAlert.objects.select_related("driver", "bus")
        return queryset if self.request.user.is_fleet_admin else queryset.filter(driver=self.request.user)

    def perform_create(self, serializer) -> None:
        bus = serializer.validated_data.get("bus")
        if self.request.user.is_driver and (not bus or not bus.schedules.filter(driver=self.request.user, is_active=True).exists()):
            raise PermissionDenied("Choose a bus assigned to your schedule.")
        incident = serializer.save(driver=self.request.user)
        notification = Notification.objects.create(title=f"{incident.alert_type}: transport incident", message=incident.description or "Driver requested assistance.", target_role="ADMIN", is_emergency_broadcast=incident.severity == "CRITICAL")
        broadcast_notification(notification)


class IncidentAlertResolveView(generics.UpdateAPIView):
    serializer_class = IncidentAlertSerializer
    queryset = IncidentAlert.objects.all()
    permission_classes = [IsAdmin]

    def perform_update(self, serializer) -> None:
        serializer.save(is_resolved=True)



@api_view(["POST"])
def mark_all_notifications_read(request):
    queryset = Notification.objects.all()
    if not request.user.is_fleet_admin:
        queryset = queryset.filter(target_role__in=["ALL", request.user.role])
    unread = list(queryset.exclude(read_by=request.user))
    if unread:
        request.user.read_notifications.add(*unread)
    return Response({"detail": "All visible announcements marked as read."})
