"""
Custom User model for the Smart Hospital Queue & Appointment Management System.

We use email as the unique identifier instead of Django's default username,
since hospital staff and patients naturally identify themselves by email,
and it avoids the extra cognitive step of inventing a username.

The `role` field enables fast permission checks without needing to join
against separate profile tables. Role-specific details (specialization,
blood group, etc.) live in separate Profile models in a later step.
"""

import uuid
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models

from .managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User model, identified by email instead of username.
    """

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        DOCTOR = "DOCTOR", "Doctor"
        RECEPTIONIST = "RECEPTIONIST", "Receptionist"
        PATIENT = "PATIENT", "Patient"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)
    phone_number = models.CharField(max_length=15, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.PATIENT)

    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        db_table = "users"
        verbose_name = "User"
        verbose_name_plural = "Users"
        indexes = [
            models.Index(fields=["role"]),
            models.Index(fields=["email"]),
        ]

    def __str__(self):
        return f"{self.get_full_name()} ({self.role})"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def get_short_name(self):
        return self.first_name


class PatientProfile(models.Model):
    """
    Additional fields specific to users with the PATIENT role.
    Linked one-to-one with User — every patient has exactly one profile,
    and every profile belongs to exactly one user.
    """

    class BloodGroup(models.TextChoices):
        A_POS = "A+", "A+"
        A_NEG = "A-", "A-"
        B_POS = "B+", "B+"
        B_NEG = "B-", "B-"
        O_POS = "O+", "O+"
        O_NEG = "O-", "O-"
        AB_POS = "AB+", "AB+"
        AB_NEG = "AB-", "AB-"

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="patient_profile", primary_key=True
    )
    date_of_birth = models.DateField(null=True, blank=True)
    blood_group = models.CharField(max_length=3, choices=BloodGroup.choices, blank=True)
    address = models.TextField(blank=True)
    emergency_contact_name = models.CharField(max_length=150, blank=True)
    emergency_contact_phone = models.CharField(max_length=15, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "patient_profiles"
        verbose_name = "Patient Profile"
        verbose_name_plural = "Patient Profiles"

    def __str__(self):
        return f"Patient Profile: {self.user.get_full_name()}"


class DoctorProfile(models.Model):
    """
    Additional fields specific to users with the DOCTOR role.
    """

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="doctor_profile", primary_key=True
    )
    specialization = models.CharField(max_length=150)
    license_number = models.CharField(max_length=100, unique=True, null=True, blank=True, default=None)
    years_of_experience = models.PositiveIntegerField(default=0)
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    department = models.CharField(max_length=150, blank=True)
    is_available = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "doctor_profiles"
        verbose_name = "Doctor Profile"
        verbose_name_plural = "Doctor Profiles"
        indexes = [
            models.Index(fields=["department"]),
            models.Index(fields=["is_available"]),
        ]

    def __str__(self):
        return f"Dr. {self.user.get_full_name()} ({self.specialization})"


class ReceptionistProfile(models.Model):
    """
    Additional fields specific to users with the RECEPTIONIST role.
    """

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="receptionist_profile", primary_key=True
    )
    desk_number = models.CharField(max_length=20, blank=True)
    department = models.CharField(max_length=150, blank=True)
    shift = models.CharField(max_length=50, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "receptionist_profiles"
        verbose_name = "Receptionist Profile"
        verbose_name_plural = "Receptionist Profiles"

    def __str__(self):
        return f"Receptionist: {self.user.get_full_name()}"