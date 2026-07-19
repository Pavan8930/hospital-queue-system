"""
Permissions for the reports app.
"""

from rest_framework.permissions import BasePermission

from apps.users.models import User


class CanViewReports(BasePermission):
    """
    Only doctors, receptionists, and admins can view operational
    reports — patients have no legitimate need to see aggregate
    hospital statistics.
    """

    message = "You do not have permission to view reports."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user and user.is_authenticated
            and user.role in [User.Role.DOCTOR, User.Role.RECEPTIONIST, User.Role.ADMIN]
        )