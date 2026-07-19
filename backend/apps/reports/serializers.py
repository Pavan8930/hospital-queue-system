"""
Serializers for the reports app. All plain Serializers, not
ModelSerializers, since these represent computed/aggregated data,
not direct database rows.
"""

from rest_framework import serializers


class DailySummarySerializer(serializers.Serializer):
    date = serializers.DateField()
    total = serializers.IntegerField()
    pending = serializers.IntegerField()
    confirmed = serializers.IntegerField()
    completed = serializers.IntegerField()
    cancelled = serializers.IntegerField()
    no_show = serializers.IntegerField()


class DoctorLoadSerializer(serializers.Serializer):
    doctor_id = serializers.UUIDField()
    doctor__first_name = serializers.CharField()
    doctor__last_name = serializers.CharField()
    appointment_count = serializers.IntegerField()


class WaitTimeStatsSerializer(serializers.Serializer):
    avg_wait_seconds = serializers.FloatField(allow_null=True)
    avg_consultation_seconds = serializers.FloatField(allow_null=True)
    total_completed = serializers.IntegerField()


class DateRangeQuerySerializer(serializers.Serializer):
    date_from = serializers.DateField()
    date_to = serializers.DateField()

    def validate(self, attrs):
        if attrs["date_from"] > attrs["date_to"]:
            raise serializers.ValidationError("date_from must not be after date_to.")
        return attrs


class DateQuerySerializer(serializers.Serializer):
    date = serializers.DateField(required=False)


class WaitTimeQuerySerializer(serializers.Serializer):
    doctor_id = serializers.UUIDField(required=False)
    date = serializers.DateField(required=False)