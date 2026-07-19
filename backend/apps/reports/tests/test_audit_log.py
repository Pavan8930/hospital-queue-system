"""
Tests for audit logging.
"""

import pytest
from datetime import date, time

from apps.users.models import User
from apps.doctors.models import DoctorSchedule
from apps.appointments.models import Appointment
from apps.appointments.services import AppointmentService
from apps.reports.models import AuditLog


@pytest.fixture(autouse=True)
def celery_eager_mode(settings):
    settings.CELERY_TASK_ALWAYS_EAGER = True
    settings.CELERY_TASK_EAGER_PROPAGATES = True


@pytest.mark.django_db
class TestAuditLogging:

    def setup_method(self):
        self.doctor = User.objects.create_user(
            email="draudit@test.com", password="TestPass123",
            first_name="Audit", last_name="Doctor", role=User.Role.DOCTOR,
        )
        self.patient = User.objects.create_user(
            email="pataudit@test.com", password="TestPass123",
            first_name="Audit", last_name="Patient", role=User.Role.PATIENT,
        )
        DoctorSchedule.objects.create(
            doctor=self.doctor, day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0), end_time=time(10, 0), slot_duration_minutes=15,
        )

    def test_status_change_creates_audit_log(self):
        appointment = AppointmentService.book_appointment(
            patient_id=self.patient.id, doctor_id=self.doctor.id,
            appointment_date=date(2026, 7, 20), start_time=time(9, 0),
            end_time=time(9, 15), booked_by=self.patient,
        )

        AppointmentService.transition_status(
            appointment_id=appointment.id, new_status=Appointment.Status.CONFIRMED,
            actor=self.doctor,
        )

        log_entry = AuditLog.objects.get(
            target_type="Appointment", target_id=appointment.id,
            action="APPOINTMENT_STATUS_CHANGED",
        )
        assert log_entry.actor == self.doctor
        assert log_entry.details == {"from": "PENDING", "to": "CONFIRMED"}

    def test_check_in_creates_audit_log(self):
        appointment = AppointmentService.book_appointment(
            patient_id=self.patient.id, doctor_id=self.doctor.id,
            appointment_date=date(2026, 7, 20), start_time=time(9, 0),
            end_time=time(9, 15), booked_by=self.patient,
        )
        AppointmentService.transition_status(
            appointment_id=appointment.id, new_status=Appointment.Status.CONFIRMED,
            actor=self.doctor,
        )

        import unittest.mock
        with unittest.mock.patch("apps.appointments.services.timezone.localdate", return_value=date(2026, 7, 20)):
            AppointmentService.check_in(check_in_token=appointment.check_in_token)

        assert AuditLog.objects.filter(
            target_type="Appointment", target_id=appointment.id,
            action="PATIENT_CHECKED_IN",
        ).exists()

    def test_audit_log_survives_actor_deletion(self):
        appointment = AppointmentService.book_appointment(
            patient_id=self.patient.id, doctor_id=self.doctor.id,
            appointment_date=date(2026, 7, 20), start_time=time(9, 0),
            end_time=time(9, 15), booked_by=self.patient,
        )
        AppointmentService.transition_status(
            appointment_id=appointment.id, new_status=Appointment.Status.CONFIRMED,
            actor=self.doctor,
        )

        self.doctor.delete()

        log_entry = AuditLog.objects.get(
            target_type="Appointment", target_id=appointment.id,
            action="APPOINTMENT_STATUS_CHANGED",
        )
        assert log_entry.actor is None  # SET_NULL preserved the log, cleared the actor