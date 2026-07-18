"""
Views for the patients app. Kept thin per Rule 11.
"""

from rest_framework import generics, permissions

from apps.users.permissions import IsDoctor

from .serializers import MedicalRecordSerializer
from .services import MedicalRecordService
from .permissions import CanAccessPatientRecords


class PatientMedicalRecordListCreateView(generics.ListCreateAPIView):
    """
    GET: List all medical records for a given patient
         (accessible to the patient themselves, any doctor, or admin).
    POST: Create a new medical record for a given patient
          (doctors only).
    """

    serializer_class = MedicalRecordSerializer
    permission_classes = [permissions.IsAuthenticated, CanAccessPatientRecords]

    def get_permissions(self):
        # Only doctors may create records; viewing has broader access
        # via CanAccessPatientRecords.
        if self.request.method == "POST":
            return [permissions.IsAuthenticated(), IsDoctor()]
        return super().get_permissions()

    def get_queryset(self):
        return MedicalRecordService.get_records_for_patient(
            patient_id=self.kwargs["patient_id"]
        )

    def perform_create(self, serializer):
        record = MedicalRecordService.create_record(
            doctor=self.request.user,
            patient_id=self.kwargs["patient_id"],
            validated_data=serializer.validated_data,
        )
        serializer.instance = record