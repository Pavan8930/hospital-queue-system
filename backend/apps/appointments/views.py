"""
Views for the appointments app. Kept thin — booking logic and status
transitions are delegated entirely to the service layer (Rule 11).
"""

from rest_framework import generics, permissions, status as http_status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from drf_spectacular.utils import extend_schema
from .filters import AppointmentFilter

from .models import Appointment
from .serializers import (
    AppointmentSerializer,
    BookAppointmentSerializer,
    TransitionStatusSerializer,
)
from .services import AppointmentService, AppointmentBookingError
from .permissions import CanBookAppointment, CanManageAppointment


class BookAppointmentView(APIView):
    """
    POST: Book a new appointment. Patients book for themselves;
    receptionists must specify which patient it's for.
    """

    permission_classes = [permissions.IsAuthenticated, CanBookAppointment]
    @extend_schema(request=BookAppointmentSerializer, responses=AppointmentSerializer)
    def post(self, request):
        serializer = BookAppointmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Patients book for themselves; receptionists must pass patient_id.
        if request.user.role == "PATIENT":
            patient_id = request.user.id
        else:
            patient_id = request.data.get("patient_id")
            if not patient_id:
                raise ValidationError({"patient_id": "This field is required for receptionist bookings."})

        try:
            appointment = AppointmentService.book_appointment(
                patient_id=patient_id,
                doctor_id=data["doctor_id"],
                appointment_date=data["appointment_date"],
                start_time=data["start_time"],
                end_time=data["end_time"],
                booked_by=request.user,
                reason=data.get("reason", ""),
            )
        except AppointmentBookingError as e:
            raise ValidationError({"detail": str(e)})

        return Response(
            AppointmentSerializer(appointment).data,
            status=http_status.HTTP_201_CREATED,
        )

class MyAppointmentsListView(generics.ListAPIView):
    """
    Lists appointments relevant to the logged-in user:
    - Patients see their own appointments.
    - Doctors see appointments booked with them.
    - Receptionists/admins see everything.

    Supports filtering (?status=, ?doctor=, ?date_from=, ?date_to=),
    free-text search (?search=) across patient/doctor names, and
    ordering (?ordering=appointment_date or ?ordering=-appointment_date).
    """

    serializer_class = AppointmentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_class = AppointmentFilter
    search_fields = ["patient__first_name", "patient__last_name", "doctor__first_name", "doctor__last_name", "reason"]
    ordering_fields = ["appointment_date", "start_time", "created_at"]
    ordering = ["appointment_date", "start_time"]  # default ordering

    def get_queryset(self):
        user = self.request.user
        qs = Appointment.objects.select_related("patient", "doctor")

        if user.role == "PATIENT":
            return qs.filter(patient=user)
        if user.role == "DOCTOR":
            return qs.filter(doctor=user)
        return qs  # receptionist / admin see all


class AppointmentDetailView(generics.RetrieveAPIView):
    """
    View a single appointment's details.
    """

    serializer_class = AppointmentSerializer
    permission_classes = [permissions.IsAuthenticated, CanManageAppointment]
    queryset = Appointment.objects.select_related("patient", "doctor")


class TransitionAppointmentStatusView(APIView):
    """
    PATCH: Change an appointment's status (confirm, cancel, complete, no-show).
    """

    permission_classes = [permissions.IsAuthenticated, CanManageAppointment]
    @extend_schema(request=TransitionStatusSerializer, responses=AppointmentSerializer)
    def patch(self, request, pk):
        appointment = generics.get_object_or_404(Appointment, pk=pk)
        self.check_object_permissions(request, appointment)

        serializer = TransitionStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            updated = AppointmentService.transition_status(
                appointment_id=pk,
                new_status=serializer.validated_data["status"],
                actor=request.user,
            )
        except AppointmentBookingError as e:
            raise ValidationError({"detail": str(e)})

        return Response(AppointmentSerializer(updated).data)