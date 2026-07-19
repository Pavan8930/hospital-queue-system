"""
Tests for QR check-in token generation and the check-in flow.
"""

import pytest
from datetime import date, time

from apps.users.models import User
from apps.doctors.models import DoctorSchedule
from apps.appointments.models import Appointment
from apps.appointments import services as appointment_services
from apps.appointments.services import AppointmentService, AppointmentBookingError
from apps.queues.models import QueueEntry


@pytest.mark.django_db
class TestCheckIn:

    def setup_method(self):
        self.doctor = User.objects.create_user(
            email="drcheckin@test.com", password="TestPass123",
            first_name="Check", last_name="Doctor", role=User.Role.DOCTOR,
        )
        self.patient = User.objects.create_user(
            email="patcheckin@test.com", password="TestPass123",
            first_name="Check", last_name="Patient", role=User.Role.PATIENT,
        )
        DoctorSchedule.objects.create(
            doctor=self.doctor, day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0), end_time=time(10, 0), slot_duration_minutes=15,
        )

    def _book_and_confirm(self, appointment_date):
        appointment = AppointmentService.book_appointment(
            patient_id=self.patient.id, doctor_id=self.doctor.id,
            appointment_date=appointment_date, start_time=time(9, 0),
            end_time=time(9, 15), booked_by=self.patient,
        )
        AppointmentService.transition_status(
            appointment_id=appointment.id, new_status=Appointment.Status.CONFIRMED,
            actor=self.doctor,
        )
        return appointment

    def test_each_appointment_gets_a_unique_check_in_token(self):
        appt1 = self._book_and_confirm(date(2026, 7, 20))
        appt2 = AppointmentService.book_appointment(
            patient_id=self.patient.id, doctor_id=self.doctor.id,
            appointment_date=date(2026, 7, 20), start_time=time(9, 15),
            end_time=time(9, 30), booked_by=self.patient,
        )

        assert appt1.check_in_token != appt2.check_in_token

    def test_generate_qr_returns_valid_png_bytes(self):
        appointment = self._book_and_confirm(date(2026, 7, 20))

        buffer = AppointmentService.generate_check_in_qr(appointment)
        content = buffer.read()

        assert content.startswith(b"\x89PNG")  # PNG file signature

    def test_check_in_adds_appointment_to_queue(self, monkeypatch):
        appointment = self._book_and_confirm(date(2026, 7, 20))  # a Monday
        monkeypatch.setattr(
            appointment_services.timezone, "localdate", lambda: date(2026, 7, 20)
        )

        result = AppointmentService.check_in(check_in_token=appointment.check_in_token)

        assert result.id == appointment.id
        assert QueueEntry.objects.filter(appointment=appointment).exists()

    def test_check_in_rejects_invalid_token(self):
        import uuid
        with pytest.raises(AppointmentBookingError, match="Invalid check-in code"):
            AppointmentService.check_in(check_in_token=uuid.uuid4())

    def test_check_in_rejects_unconfirmed_appointment(self):
        appointment = AppointmentService.book_appointment(
            patient_id=self.patient.id, doctor_id=self.doctor.id,
            appointment_date=date.today() if date.today().weekday() == 0 else date(2026, 7, 20),
            start_time=time(9, 30), end_time=time(9, 45), booked_by=self.patient,
        )  # left PENDING

        with pytest.raises(AppointmentBookingError, match="Only confirmed appointments"):
            AppointmentService.check_in(check_in_token=appointment.check_in_token)

    def test_check_in_rejects_wrong_date(self):
        # Confirmed, but for a future Monday, not today.
        appointment = self._book_and_confirm(date(2026, 7, 27))  # a different Monday

        with pytest.raises(AppointmentBookingError, match="not scheduled for today"):
            AppointmentService.check_in(check_in_token=appointment.check_in_token)

    def test_check_in_twice_fails_second_time(self, monkeypatch):
        appointment = self._book_and_confirm(date(2026, 7, 20))  # a Monday
        monkeypatch.setattr(
            appointment_services.timezone, "localdate", lambda: date(2026, 7, 20)
        )

        AppointmentService.check_in(check_in_token=appointment.check_in_token)

        with pytest.raises(AppointmentBookingError):
            AppointmentService.check_in(check_in_token=appointment.check_in_token)