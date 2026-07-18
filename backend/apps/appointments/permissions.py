"""
Custom permissions for the appointments app.
"""

from rest_framework.permissions import BasePermission

from apps.users.models import User


class CanBookAppointment(BasePermission):
    """
    Patients can book their own appointments. Receptionists can book
    on behalf of any patient. Doctors and admins are not expected to
    book appointments through this endpoint.
    """

    message = "Only patients or receptionists can book appointments."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user and user.is_authenticated
            and user.role in [User.Role.PATIENT, User.Role.RECEPTIONIST]
        )


class CanManageAppointment(BasePermission):
    """
    Object-level permission: the patient who owns the appointment,
    the doctor assigned to it, a receptionist, or an admin can view
    or update it. Anyone else (e.g. a different patient) is blocked.
    """

    message = "You do not have permission to manage this appointment."

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role in [User.Role.ADMIN, User.Role.RECEPTIONIST]:
            return True
        if user.role == User.Role.DOCTOR:
            return obj.doctor_id == user.id
        if user.role == User.Role.PATIENT:
            return obj.patient_id == user.id
        return False