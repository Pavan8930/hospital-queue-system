"""
Serializers for the queues app.
"""

from rest_framework import serializers

from .models import QueueEntry


class QueueEntrySerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(source="appointment.patient.get_full_name", read_only=True)
    doctor_name = serializers.CharField(source="doctor.get_full_name", read_only=True)

    class Meta:
        model = QueueEntry
        fields = [
            "id",
            "appointment",
            "patient_name",
            "doctor",
            "doctor_name",
            "queue_date",
            "token_number",
            "status",
            "is_emergency",
            "called_at",
            "started_at",
            "completed_at",
            "created_at",
        ]
        read_only_fields = fields  # Entire object is system-generated; nothing is directly editable via this serializer.


class AddToQueueSerializer(serializers.Serializer):
    """
    Validates input for adding an appointment to the queue.
    """

    appointment_id = serializers.UUIDField()
    is_emergency = serializers.BooleanField(required=False, default=False)


class TransitionQueueStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=QueueEntry.Status.choices)