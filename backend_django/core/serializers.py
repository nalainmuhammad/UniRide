"""Validated account and communication contracts."""
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import StudentProfile, DriverProfile, Notification, IncidentAlert

User = get_user_model()


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs: dict) -> dict:
        identifier = attrs.get("username", "").strip()
        if "@" in identifier:
            matches = User.objects.filter(email__iexact=identifier)
            if matches.count() == 1:
                attrs["username"] = matches.first().username
        result = super().validate(attrs)
        result["user"] = UserSerializer(self.user).data
        return result

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        return token


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "role", "phone", "is_active", "date_joined"]
        read_only_fields = ["id", "date_joined", "username", "role", "is_active"]

    def validate_email(self, value: str) -> str:
        if User.objects.filter(email__iexact=value).exclude(pk=getattr(self.instance, "pk", None)).exists():
            raise serializers.ValidationError("This email is already registered.")
        return value


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    password_confirm = serializers.CharField(write_only=True)
    roll_number = serializers.CharField(max_length=50, write_only=True)

    class Meta:
        model = User
        fields = ["username", "email", "first_name", "last_name", "role", "phone", "password", "password_confirm", "roll_number"]
        extra_kwargs = {"email": {"required": True}, "first_name": {"required": True}}

    def validate(self, attrs: dict) -> dict:
        if attrs.get("role", "STUDENT") != "STUDENT":
            raise serializers.ValidationError({"role": "Staff accounts must be created by an administrator."})
        if attrs["password"] != attrs.pop("password_confirm"):
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        if StudentProfile.objects.filter(roll_number__iexact=attrs["roll_number"]).exists():
            raise serializers.ValidationError({"roll_number": "This roll number is already registered."})
        if User.objects.filter(email__iexact=attrs["email"]).exists():
            raise serializers.ValidationError({"email": "This email is already registered."})
        validate_password(attrs["password"], User(username=attrs["username"], email=attrs["email"]))
        return attrs

    @transaction.atomic
    def create(self, validated_data: dict) -> User:
        roll = validated_data.pop("roll_number")
        user = User.objects.create_user(**validated_data)
        StudentProfile.objects.create(user=user, roll_number=roll)
        return user


class StudentProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    route_name = serializers.CharField(source="assigned_route.name", read_only=True, default="")
    bus_number = serializers.CharField(source="assigned_bus.bus_number", read_only=True, default="")
    stop_name = serializers.CharField(source="default_stop.name", read_only=True, default="")

    class Meta:
        model = StudentProfile
        fields = ["id", "user", "roll_number", "emergency_contact", "address", "default_stop", "bus_pass_active", "department", "semester", "assigned_route", "assigned_bus", "route_name", "bus_number", "stop_name", "is_synthetic"]
        read_only_fields = ["id", "is_synthetic"]

    def validate(self, attrs: dict) -> dict:
        route = attrs.get("assigned_route", getattr(self.instance, "assigned_route", None))
        stop = attrs.get("default_stop", getattr(self.instance, "default_stop", None))
        bus = attrs.get("assigned_bus", getattr(self.instance, "assigned_bus", None))
        if route and stop and not route.route_stops.filter(stop=stop).exists():
            raise serializers.ValidationError({"default_stop": "The pickup stop is not on the assigned route."})
        if route and bus and not bus.schedules.filter(route=route, is_active=True).exists():
            raise serializers.ValidationError({"assigned_bus": "This bus does not serve the assigned route."})
        return attrs

    @transaction.atomic
    def update(self, instance, validated_data):
        from transit.models import Bus
        bus = validated_data.get("assigned_bus", instance.assigned_bus)
        if bus:
            bus = Bus.objects.select_for_update().get(pk=bus.pk)
            if not bus.is_active or bus.status == "MAINTENANCE":
                raise serializers.ValidationError({"assigned_bus": "Choose an available bus."})
            count = StudentProfile.objects.filter(assigned_bus=bus, user__is_active=True, bus_pass_active=True).exclude(pk=instance.pk).count()
            if validated_data.get("bus_pass_active", instance.bus_pass_active) and count >= bus.capacity:
                raise serializers.ValidationError({"assigned_bus": "This bus has no remaining assigned capacity."})
        return super().update(instance, validated_data)


class DriverProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    bus_number = serializers.CharField(source="assigned_bus.bus_number", read_only=True, default="")

    class Meta:
        model = DriverProfile
        fields = ["id", "user", "license_number", "experience_years", "rating_score", "assigned_bus", "bus_number"]
        read_only_fields = ["id", "rating_score"]


class AdminUserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False)
    roll_number = serializers.CharField(write_only=True, required=False)
    student_profile = StudentProfileSerializer(read_only=True)
    driver_profile = DriverProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "role", "phone", "is_active", "password", "roll_number", "student_profile", "driver_profile"]

    def validate(self, attrs: dict) -> dict:
        if self.instance and attrs.get("role", self.instance.role) != self.instance.role:
            raise serializers.ValidationError({"role": "Account roles cannot be changed. Create a separate staff account."})
        if not self.instance and not attrs.get("password"):
            raise serializers.ValidationError({"password": "An initial password is required."})
        if attrs.get("password"):
            validate_password(attrs["password"])
        if not self.instance and attrs.get("role", "STUDENT") == "STUDENT":
            roll = attrs.get("roll_number", "")
            if not roll or StudentProfile.objects.filter(roll_number=roll).exists():
                raise serializers.ValidationError({"roll_number": "Provide a unique roll number."})
        email = attrs.get("email")
        if email and User.objects.filter(email__iexact=email).exclude(pk=getattr(self.instance, "pk", None)).exists():
            raise serializers.ValidationError({"email": "Email is already registered."})
        return attrs

    @transaction.atomic
    def create(self, validated_data: dict) -> User:
        roll = validated_data.pop("roll_number", "")
        user = User.objects.create_user(**validated_data)
        if user.is_student:
            StudentProfile.objects.create(user=user, roll_number=roll)
        elif user.is_driver:
            DriverProfile.objects.create(user=user)
        return user

    def update(self, instance: User, validated_data: dict) -> User:
        validated_data.pop("roll_number", None)
        password = validated_data.pop("password", None)
        instance = super().update(instance, validated_data)
        if password:
            instance.set_password(password)
            instance.save(update_fields=["password"])
        return instance


class NotificationSerializer(serializers.ModelSerializer):
    is_read = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = ["id", "title", "message", "target_role", "is_emergency_broadcast", "created_at", "is_read"]
        read_only_fields = ["id", "created_at"]

    def get_is_read(self, obj: Notification) -> bool:
        request = self.context.get("request")
        return bool(request and any(user.id == request.user.id for user in obj.read_by.all()))


class IncidentAlertSerializer(serializers.ModelSerializer):
    driver_name = serializers.CharField(source="driver.get_full_name", read_only=True)

    class Meta:
        model = IncidentAlert
        fields = ["id", "driver", "driver_name", "bus", "severity", "alert_type", "description", "latitude", "longitude", "is_resolved", "created_at"]
        read_only_fields = ["id", "created_at", "driver", "is_resolved"]

