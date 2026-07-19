"""
Service layer for appointments.
Contains the actual booking logic, including protection against
double-booking under concurrent requests, and status transition
enforcement using the Appointment model's state machine.
"""

import io

import qrcode
from django.db import transaction, IntegrityError
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework.exceptions import ValidationError as DRFValidationError

from apps.doctors.services import DoctorAvailabilityService
from .models import Appointment


class AppointmentBookingError(Exception):
    """Raised when a booking cannot be completed for a business reason."""
    pass


class AppointmentService:
    """
    Handles appointment creation and status transitions.
    """

    @staticmethod
    @transaction.atomic
    def book_appointment(*, patient_id, doctor_id, appointment_date, start_time, end_time, booked_by, reason=""):
        """
        Books an appointment for a patient with a doctor, at a specific
        date/time slot. Protected against race conditions in two layers:

        1. select_for_update() locks matching rows for the duration of
           this transaction, so two concurrent requests trying to book
           the exact same slot will be serialized (one waits for the
           other) rather than both proceeding simultaneously.
        2. The database's partial UniqueConstraint (from the model) is
           the final guarantee — even if step 1 somehow didn't fully
           prevent a race, the database itself will reject a duplicate
           active booking, which we catch below and convert into a
           clean, friendly error.
        """
        # Step 1: verify the slot is actually part of the doctor's
        # schedule at all (not booking a random, non-scheduled time).
        available_slots = DoctorAvailabilityService.get_slots_for_date(
            doctor_id=doctor_id, target_date=appointment_date
        )
        if (start_time, end_time) not in available_slots:
            raise AppointmentBookingError(
                "The requested time slot is not part of this doctor's schedule."
            )

        # Step 2: lock any existing active appointments for this exact
        # doctor/date/time, so a concurrent request can't slip in
        # between our check and our insert.
        existing = Appointment.objects.select_for_update().filter(
            doctor_id=doctor_id,
            appointment_date=appointment_date,
            start_time=start_time,
            status__in=[Appointment.Status.PENDING, Appointment.Status.CONFIRMED],
        )
        if existing.exists():
            raise AppointmentBookingError("This slot has already been booked.")

        try:
            appointment = Appointment.objects.create(
                patient_id=patient_id,
                doctor_id=doctor_id,
                appointment_date=appointment_date,
                start_time=start_time,
                end_time=end_time,
                booked_by=booked_by,
                reason=reason,
            )
        except IntegrityError:
            # Final safety net: the database constraint itself caught
            # a race that somehow slipped past the checks above.
            raise AppointmentBookingError("This slot has already been booked.")

        return appointment

    @staticmethod
    @transaction.atomic
    def transition_status(*, appointment_id, new_status, actor):
        """
        Moves an appointment to a new status, enforcing the model's
        valid-transition rules.
        """
        appointment = Appointment.objects.select_for_update().get(id=appointment_id)

        if not appointment.can_transition_to(new_status):
            raise AppointmentBookingError(
                f"Cannot change status from {appointment.status} to {new_status}."
            )

        old_status = appointment.status
        appointment.status = new_status
        appointment.full_clean()
        appointment.save(update_fields=["status", "updated_at"])

        from apps.reports.services import AuditLogService
        AuditLogService.log(
            actor=actor,
            action="APPOINTMENT_STATUS_CHANGED",
            target_type="Appointment",
            target_id=appointment.id,
            details={"from": old_status, "to": new_status},
        )

        if new_status == Appointment.Status.CONFIRMED:
            from .tasks import send_appointment_confirmation_email
            send_appointment_confirmation_email.delay(appointment_id=str(appointment.id))

        return appointment
    @staticmethod
    def generate_check_in_qr(appointment: Appointment) -> io.BytesIO:
        """
        Generates a QR code PNG image encoding the appointment's
        check-in token. Returns an in-memory bytes buffer, ready to
        be served directly as an HTTP response.
        """
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=10,
            border=4,
        )
        qr.add_data(str(appointment.check_in_token))
        qr.make(fit=True)

        image = qr.make_image(fill_color="black", back_color="white")

        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        buffer.seek(0)
        return buffer

    @staticmethod
    @transaction.atomic
    def check_in(*, check_in_token) -> Appointment:
        """
        Validates a scanned check-in token and adds the corresponding
        appointment to today's queue. Import is local to avoid a
        circular dependency between appointments and queues services.
        """
        from apps.queues.services import QueueService, QueueError

        try:
            appointment = Appointment.objects.select_for_update().get(
                check_in_token=check_in_token
            )
        except Appointment.DoesNotExist:
            raise AppointmentBookingError("Invalid check-in code.")

        if appointment.status != Appointment.Status.CONFIRMED:
            raise AppointmentBookingError(
                "Only confirmed appointments can be checked in."
            )

        if appointment.appointment_date != timezone.localdate():
            raise AppointmentBookingError(
                "This appointment is not scheduled for today."
            )

        try:
            QueueService.add_to_queue(appointment_id=appointment.id)
        except QueueError as e:
            raise AppointmentBookingError(str(e))

        from apps.reports.services import AuditLogService
        AuditLogService.log(
            actor=appointment.patient,
            action="PATIENT_CHECKED_IN",
            target_type="Appointment",
            target_id=appointment.id,
        )

        return appointment