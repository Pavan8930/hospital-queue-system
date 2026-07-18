"""
Serializers for the patients app.
"""

from rest_framework import serializers

from .models import MedicalRecord


class MedicalRecordSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source="doctor.get_full_name", read_only=True, default=None)
    patient_name = serializers.CharField(source="patient.get_full_name", read_only=True)

    class Meta:
        model = MedicalRecord
        fields = [
            "id",
            "patient",
            "patient_name",
            "doctor",
            "doctor_name",
            "diagnosis",
            "notes",
            "prescribed_medication",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "patient", "doctor", "created_at", "updated_at"]