"""
Service layer for the users app.
Contains business logic for user creation — kept separate from views
so it can be tested and reused independently of HTTP request/response
handling (Rule 11: no business logic in views).
"""

from django.db import transaction

from .models import User, PatientProfile, DoctorProfile, ReceptionistProfile


class UserRegistrationService:
    """
    Handles the actual creation of a User plus their role-specific
    profile, as a single atomic operation.
    """

    # Maps each role to the profile model that should be created for it.
    PROFILE_MODEL_MAP = {
        User.Role.PATIENT: PatientProfile,
        User.Role.DOCTOR: DoctorProfile,
        User.Role.RECEPTIONIST: ReceptionistProfile,
    }

    @classmethod
    @transaction.atomic
    def register_user(cls, validated_data: dict) -> User:
        """
        Creates a new User and its matching profile in a single
        database transaction. If profile creation fails for any
        reason, the user creation is rolled back too — we never
        want a User to exist without their corresponding profile.
        """
        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        role = validated_data.get("role", User.Role.PATIENT)

        user = User.objects.create_user(password=password, **validated_data)

        profile_model = cls.PROFILE_MODEL_MAP.get(role)
        if profile_model:
            profile_model.objects.create(user=user)

        return user