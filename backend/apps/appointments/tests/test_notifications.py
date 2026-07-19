"""
Tests for the appointment confirmation email task.
"""

import pytest
from datetime import date, time
from django.core import mail

from apps.users.models import User
from apps.doctors.models import DoctorSchedule
from apps.appointments.models import Appointment
from apps.appointments.services import AppointmentService


@pytest.fixture(autouse=True)
def celery_eager_mode(settings):
    """
    Runs Celery tasks synchronously (no real broker/worker needed)
    for every test in this file, and ensures task exceptions
    surface as test failures rather than being silently swallowed.
    """
    settings.CELERY_TASK_ALWAYS_EAGER = True
    settings.CELERY_TASK_EAGER_PROPAGATES = True


@pytest.mark.django_db
class TestAppointmentConfirmationEmail:

    def setup_method(self):
        self.doctor = User.objects.create_user(
            email="dremail@test.com",
            password="TestPass123",
            first_name="Email",
            last_name="Doctor",
            role=User.Role.DOCTOR,
        )
        self.patient = User.objects.create_user(
            email="patemail@test.com",
            password="TestPass123",
            first_name="Email",
            last_name="Patient",
            role=User.Role.PATIENT,
        )
        DoctorSchedule.objects.create(
            doctor=self.doctor,
            day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0),
            end_time=time(10, 0),
            slot_duration_minutes=15,
        )

    def test_confirming_appointment_sends_email(self):
        appointment = AppointmentService.book_appointment(
            patient_id=self.patient.id,
            doctor_id=self.doctor.id,
            appointment_date=date(2026, 7, 20),
            start_time=time(9, 0),
            end_time=time(9, 15),
            booked_by=self.patient,
        )

        AppointmentService.transition_status(
            appointment_id=appointment.id,
            new_status=Appointment.Status.CONFIRMED,
            actor=self.doctor,
        )

        assert len(mail.outbox) == 1
        sent_email = mail.outbox[0]
        assert sent_email.to == [self.patient.email]
        assert "confirmed" in sent_email.subject.lower()

    def test_cancelling_appointment_does_not_send_confirmation_email(self):
        appointment = AppointmentService.book_appointment(
            patient_id=self.patient.id,
            doctor_id=self.doctor.id,
            appointment_date=date(2026, 7, 20),
            start_time=time(9, 0),
            end_time=time(9, 15),
            booked_by=self.patient,
        )

        AppointmentService.transition_status(
            appointment_id=appointment.id,
            new_status=Appointment.Status.CANCELLED,
            actor=self.doctor,
        )

        assert len(mail.outbox) == 0