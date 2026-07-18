"""
Custom permissions for the patients app.
"""

from rest_framework.permissions import BasePermission

from apps.users.models import User


class CanAccessPatientRecords(BasePermission):
    """
    Allows access if the requesting user is:
    - The patient themselves (viewing their own records), OR
    - A doctor (doctors can view/create records for any patient
      they're treating — appointment-based restriction comes later
      in Phase 4), OR
    - An admin.

    Receptionists are intentionally excluded — medical history is
    sensitive clinical data outside their front-desk role.
    """

    message = "You do not have permission to access these medical records."

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False

        if user.role in [User.Role.DOCTOR, User.Role.ADMIN]:
            return True

        if user.role == User.Role.PATIENT:
            patient_id = view.kwargs.get("patient_id")
            return str(user.id) == str(patient_id)

        return False