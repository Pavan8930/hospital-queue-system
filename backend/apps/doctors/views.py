"""
Views for the doctors app. Kept thin — actual slot computation
logic lives in services.py (Rule 11).
"""

from rest_framework import generics, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from apps.users.permissions import IsDoctor

from .models import DoctorSchedule
from .serializers import (
    DoctorScheduleSerializer,
    AvailableSlotsQuerySerializer,
    TimeSlotSerializer,
)
from .services import DoctorAvailabilityService


class MyScheduleListCreateView(generics.ListCreateAPIView):
    """
    Lets a logged-in doctor view and create their own schedule blocks.
    """

    serializer_class = DoctorScheduleSerializer
    permission_classes = [permissions.IsAuthenticated, IsDoctor]

    def get_queryset(self):
        return DoctorSchedule.objects.filter(doctor=self.request.user)

    def perform_create(self, serializer):
        serializer.save(doctor=self.request.user)


class MyScheduleDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Lets a doctor view, update, or delete one of their own schedule blocks.
    """

    serializer_class = DoctorScheduleSerializer
    permission_classes = [permissions.IsAuthenticated, IsDoctor]

    def get_queryset(self):
        return DoctorSchedule.objects.filter(doctor=self.request.user)

class DoctorAvailableSlotsView(APIView):
    """
    Public-ish endpoint (any authenticated user) to view a specific
    doctor's available slots on a given date — used when a patient
    or receptionist is trying to book an appointment.
    """

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="date",
                type=OpenApiTypes.DATE,
                location=OpenApiParameter.QUERY,
                required=True,
                description="The calendar date to check availability for (YYYY-MM-DD).",
            )
        ]
    )
    def get(self, request, doctor_id):
        query_serializer = AvailableSlotsQuerySerializer(data=request.query_params)
        query_serializer.is_valid(raise_exception=True)

        slots = DoctorAvailabilityService.get_slots_for_date(
            doctor_id=doctor_id,
            target_date=query_serializer.validated_data["date"],
        )

        data = [{"start_time": s, "end_time": e} for s, e in slots]
        return Response(TimeSlotSerializer(data, many=True).data)