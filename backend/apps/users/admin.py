"""
Django admin configuration for the User model.
Lets hospital admins manage user accounts through the built-in admin panel.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User, PatientProfile, DoctorProfile, ReceptionistProfile

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Custom admin configuration since our User model uses email
    instead of username, and has an added role field.
    """

    ordering = ["email"]
    list_display = ["email", "first_name", "last_name", "role", "is_active", "is_verified"]
    list_filter = ["role", "is_active", "is_verified", "is_staff"]
    search_fields = ["email", "first_name", "last_name"]

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal Info", {"fields": ("first_name", "last_name", "phone_number")}),
        ("Role & Status", {"fields": ("role", "is_active", "is_verified")}),
        ("Permissions", {"fields": ("is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Important Dates", {"fields": ("last_login", "created_at", "updated_at")}),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "first_name", "last_name", "role", "password1", "password2"),
        }),
    )

    readonly_fields = ["created_at", "updated_at", "last_login"]

@admin.register(PatientProfile)
class PatientProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "blood_group", "date_of_birth"]
    search_fields = ["user__email", "user__first_name", "user__last_name"]


@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "specialization", "department", "is_available"]
    list_filter = ["department", "is_available"]
    search_fields = ["user__email", "license_number", "specialization"]


@admin.register(ReceptionistProfile)
class ReceptionistProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "desk_number", "department", "shift"]
    search_fields = ["user__email"]