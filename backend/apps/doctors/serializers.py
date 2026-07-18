"""
Serializers for the doctors app.
"""

from rest_framework import serializers

from .models import DoctorSchedule


class DoctorScheduleSerializer(serializers.ModelSerializer):
    day_of_week_display = serializers.CharField(source="get_day_of_week_display", read_only=True)

    class Meta:
        model = DoctorSchedule
        fields = [
            "id",
            "doctor",
            "day_of_week",
            "day_of_week_display",
            "start_time",
            "end_time",
            "slot_duration_minutes",
            "is_active",
        ]
        read_only_fields = ["id", "doctor"]

    def validate(self, attrs):
        start = attrs.get("start_time")
        end = attrs.get("end_time")
        if start and end and start >= end:
            raise serializers.ValidationError("start_time must be before end_time.")
        return attrs


class AvailableSlotsQuerySerializer(serializers.Serializer):
    """
    Validates query parameters for the 'get available slots' endpoint.
    Not tied to a model — this only validates request input shape.
    """

    date = serializers.DateField()


class TimeSlotSerializer(serializers.Serializer):
    """
    Represents one computed available slot in a response.
    Also not tied to a model — this is purely an output shape.
    """

    start_time = serializers.TimeField()
    end_time = serializers.TimeField()