"""
Serializers for the appointments app.
"""

from rest_framework import serializers

from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="patient.get_full_name", read_only=True)
    doctor_name = serializers.CharField(source="doctor.get_full_name", read_only=True)

    class Meta:
        model = Appointment
        fields = [
            "id",
            "patient",
            "patient_name",
            "doctor",
            "doctor_name",
            "appointment_date",
            "start_time",
            "end_time",
            "status",
            "reason",
            "created_at",
        ]
        read_only_fields = ["id", "patient", "status", "created_at"]


class BookAppointmentSerializer(serializers.Serializer):
    """
    Validates input for booking a new appointment. Not a ModelSerializer —
    the actual object creation (with all its business rules) happens
    in AppointmentService.book_appointment(), not here.
    """

    doctor_id = serializers.UUIDField()
    appointment_date = serializers.DateField()
    start_time = serializers.TimeField()
    end_time = serializers.TimeField()
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class TransitionStatusSerializer(serializers.Serializer):
    """
    Validates input for changing an appointment's status.
    """

    status = serializers.ChoiceField(choices=Appointment.Status.choices)