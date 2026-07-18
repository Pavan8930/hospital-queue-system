"""
Custom DRF permission classes for role-based access control.
These check the authenticated user's `role` field, allowing
endpoints to restrict access beyond just "is logged in".

Usage in a view:
    permission_classes = [IsAuthenticated, IsDoctor]
"""

from rest_framework.permissions import BasePermission

from .models import User


class IsAdmin(BasePermission):
    """Allows access only to users with the ADMIN role."""

    message = "Only admins can perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.ADMIN
        )


class IsDoctor(BasePermission):
    """Allows access only to users with the DOCTOR role."""

    message = "Only doctors can perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.DOCTOR
        )


class IsReceptionist(BasePermission):
    """Allows access only to users with the RECEPTIONIST role."""

    message = "Only receptionists can perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.RECEPTIONIST
        )


class IsPatient(BasePermission):
    """Allows access only to users with the PATIENT role."""

    message = "Only patients can perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.PATIENT
        )


class IsAdminOrReceptionist(BasePermission):
    """
    Allows access to admins or receptionists — a common combination,
    since receptionists handle front-desk operations that admins
    should also always be able to perform (e.g. managing appointments).
    """

    message = "Only admins or receptionists can perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in [User.Role.ADMIN, User.Role.RECEPTIONIST]
        )


class IsOwnerOrAdmin(BasePermission):
    """
    Object-level permission: allows access if the requesting user
    owns the object (e.g. their own patient profile) OR is an admin.
    Must be used alongside an object that has a `user` attribute.
    """

    message = "You do not have permission to access this resource."

    def has_object_permission(self, request, view, obj):
        if request.user.role == User.Role.ADMIN:
            return True
        return getattr(obj, "user", None) == request.user