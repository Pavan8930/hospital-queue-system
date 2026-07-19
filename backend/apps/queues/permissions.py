"""
Custom permissions for the queues app.
"""

from rest_framework.permissions import BasePermission

from apps.users.models import User


class CanManageQueue(BasePermission):
    """
    Doctors, receptionists, and admins can manage the queue
    (add entries, call next, mark done). Patients can only view
    their own position (handled separately via a dedicated view).
    """

    message = "Only doctors, receptionists, or admins can manage the queue."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user and user.is_authenticated
            and user.role in [User.Role.DOCTOR, User.Role.RECEPTIONIST, User.Role.ADMIN]
        )