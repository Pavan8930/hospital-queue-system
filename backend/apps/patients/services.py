"""
Service layer for medical records.
Contains business logic for creating records and checking access
rules that go beyond simple role checks (e.g. "can this specific
doctor view this specific patient's history").
"""

from .models import MedicalRecord


class MedicalRecordService:
    """
    Handles medical record creation and access-related business logic.
    """

    @staticmethod
    def create_record(doctor, patient_id, validated_data) -> MedicalRecord:
        """
        Creates a new medical record, authored by the given doctor,
        for the given patient.
        """
        return MedicalRecord.objects.create(
            patient_id=patient_id,
            doctor=doctor,
            **validated_data,
        )

    @staticmethod
    def get_records_for_patient(patient_id):
        """
        Returns all medical records for a given patient, most
        recent first (default model ordering already handles this).
        """
        return MedicalRecord.objects.filter(patient_id=patient_id).select_related("doctor")