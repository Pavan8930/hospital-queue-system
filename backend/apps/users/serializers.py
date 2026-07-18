"""
Serializers for the users app.
Serializers validate incoming JSON and convert it into Python data,
and convert Python model instances back into JSON for responses.
No business logic lives here — only validation and shape/format rules.
"""

from rest_framework import serializers

from .models import User


class UserRegistrationSerializer(serializers.ModelSerializer):
    """
    Validates registration input. Password is write-only (never
    returned in a response) and confirmed via password_confirm.
    """

    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "role",
            "password",
            "password_confirm",
        ]
        read_only_fields = ["id"]

    def validate_role(self, value):
        """
        Prevent public self-registration as ADMIN — admins should only
        be created via createsuperuser or by an existing admin, never
        through the public registration endpoint.
        """
        if value == User.Role.ADMIN:
            raise serializers.ValidationError(
                "Cannot self-register as an admin."
            )
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError(
                {"password_confirm": "Passwords do not match."}
            )
        return attrs


class UserSerializer(serializers.ModelSerializer):
    """
    Used for returning user data in API responses (e.g. after
    login, or when viewing/updating a profile) — never exposes
    the password field.
    """

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "role",
            "is_verified",
            "created_at",
        ]
        read_only_fields = ["id", "role", "is_verified", "created_at"]

from rest_framework_simplejwt.serializers import TokenObtainPairSerializer


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Extends SimpleJWT's default login serializer to include the
    logged-in user's data alongside the access/refresh tokens,
    so the frontend doesn't need a second API call after login
    just to know who logged in and what their role is.
    """

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = UserSerializer(self.user).data
        return data