"""
Tests for the reports service layer — verifies the aggregation
math itself is correct, not just that endpoints return a response.
"""

import pytest
from datetime import date, time, timedelta
from django.utils import timezone

from apps.users.models import User
from apps.doctors.models import DoctorSchedule
from apps.appointments.models import Appointment
from apps.appointments.services import AppointmentService
from apps.queues.models import QueueEntry
from apps.queues.services import QueueService
from apps.reports.services import ReportService


@pytest.fixture(autouse=True)
def celery_eager_mode(settings):
    settings.CELERY_TASK_ALWAYS_EAGER = True
    settings.CELERY_TASK_EAGER_PROPAGATES = True


@pytest.mark.django_db
class TestDailySummary:

    def setup_method(self):
        self.doctor = User.objects.create_user(
            email="drreport@test.com", password="TestPass123",
            first_name="Report", last_name="Doctor", role=User.Role.DOCTOR,
        )
        DoctorSchedule.objects.create(
            doctor=self.doctor, day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0), end_time=time(10, 0), slot_duration_minutes=15,
        )
        self.report_date = date(2026, 7, 20)  # Monday

    def _make_appointment(self, email, start_time, final_status=None):
        patient = User.objects.create_user(
            email=email, password="TestPass123",
            first_name="P", last_name="Atient", role=User.Role.PATIENT,
        )
        end_time = (timezone.datetime.combine(self.report_date, start_time) + timedelta(minutes=15)).time()
        appt = AppointmentService.book_appointment(
            patient_id=patient.id, doctor_id=self.doctor.id,
            appointment_date=self.report_date, start_time=start_time,
            end_time=end_time, booked_by=patient,
        )
        if final_status:
            AppointmentService.transition_status(
                appointment_id=appt.id, new_status=final_status, actor=self.doctor,
            )
        return appt

    def test_daily_summary_counts_by_status(self):
        self._make_appointment("d1@test.com", time(9, 0))  # stays PENDING
        self._make_appointment("d2@test.com", time(9, 15), Appointment.Status.CONFIRMED)
        self._make_appointment("d3@test.com", time(9, 30), Appointment.Status.CONFIRMED)
        appt4 = self._make_appointment("d4@test.com", time(9, 45), Appointment.Status.CONFIRMED)
        AppointmentService.transition_status(
            appointment_id=appt4.id, new_status=Appointment.Status.CANCELLED, actor=self.doctor,
        )

        summary = ReportService.get_daily_summary(report_date=self.report_date)

        assert summary["total"] == 4
        assert summary["pending"] == 1
        assert summary["confirmed"] == 2
        assert summary["cancelled"] == 1
        assert summary["completed"] == 0
        assert summary["no_show"] == 0

    def test_daily_summary_excludes_other_dates(self):
        self._make_appointment("d5@test.com", time(9, 0))

        other_date_summary = ReportService.get_daily_summary(report_date=date(2026, 7, 27))

        assert other_date_summary["total"] == 0


@pytest.mark.django_db
class TestDoctorLoad:

    def test_doctor_load_orders_busiest_first(self):
        busy_doctor = User.objects.create_user(
            email="busy@test.com", password="TestPass123",
            first_name="Busy", last_name="Doc", role=User.Role.DOCTOR,
        )
        quiet_doctor = User.objects.create_user(
            email="quiet@test.com", password="TestPass123",
            first_name="Quiet", last_name="Doc", role=User.Role.DOCTOR,
        )
        DoctorSchedule.objects.create(
            doctor=busy_doctor, day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0), end_time=time(10, 0), slot_duration_minutes=15,
        )
        DoctorSchedule.objects.create(
            doctor=quiet_doctor, day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0), end_time=time(10, 0), slot_duration_minutes=15,
        )
        booking_date = date(2026, 7, 20)

        for i, start in enumerate([time(9, 0), time(9, 15), time(9, 30)]):
            patient = User.objects.create_user(
                email=f"busypat{i}@test.com", password="TestPass123",
                first_name="P", last_name="T", role=User.Role.PATIENT,
            )
            AppointmentService.book_appointment(
                patient_id=patient.id, doctor_id=busy_doctor.id,
                appointment_date=booking_date, start_time=start,
                end_time=time(start.hour, start.minute + 15), booked_by=patient,
            )

        patient = User.objects.create_user(
            email="quietpat@test.com", password="TestPass123",
            first_name="P", last_name="T", role=User.Role.PATIENT,
        )
        AppointmentService.book_appointment(
            patient_id=patient.id, doctor_id=quiet_doctor.id,
            appointment_date=booking_date, start_time=time(9, 0),
            end_time=time(9, 15), booked_by=patient,
        )

        results = list(ReportService.get_doctor_load(date_from=booking_date, date_to=booking_date))

        assert results[0]["doctor_id"] == busy_doctor.id
        assert results[0]["appointment_count"] == 3
        assert results[1]["doctor_id"] == quiet_doctor.id
        assert results[1]["appointment_count"] == 1


@pytest.mark.django_db
class TestWaitTimeStats:

    def setup_method(self):
        self.doctor = User.objects.create_user(
            email="drwait@test.com", password="TestPass123",
            first_name="Wait", last_name="Doctor", role=User.Role.DOCTOR,
        )
        self.patient = User.objects.create_user(
            email="patwait@test.com", password="TestPass123",
            first_name="Wait", last_name="Patient", role=User.Role.PATIENT,
        )
        DoctorSchedule.objects.create(
            doctor=self.doctor, day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0), end_time=time(10, 0), slot_duration_minutes=15,
        )

    def test_wait_time_calculated_correctly(self):
        appt = AppointmentService.book_appointment(
            patient_id=self.patient.id, doctor_id=self.doctor.id,
            appointment_date=date(2026, 7, 20), start_time=time(9, 0),
            end_time=time(9, 15), booked_by=self.patient,
        )
        AppointmentService.transition_status(
            appointment_id=appt.id, new_status=Appointment.Status.CONFIRMED, actor=self.doctor,
        )
        entry = QueueService.add_to_queue(appointment_id=appt.id)

        # Manually control timestamps to test exact duration math,
        # rather than relying on real elapsed wall-clock time.
        now = timezone.now()
        entry.created_at = now
        entry.save(update_fields=["created_at"])

        QueueService.transition_status(queue_entry_id=entry.id, new_status=QueueEntry.Status.CALLED)
        entry.refresh_from_db()
        entry.called_at = now + timedelta(minutes=10)
        entry.save(update_fields=["called_at"])

        QueueService.transition_status(queue_entry_id=entry.id, new_status=QueueEntry.Status.IN_PROGRESS)
        entry.refresh_from_db()
        entry.started_at = now + timedelta(minutes=10)
        entry.save(update_fields=["started_at"])

        QueueService.transition_status(queue_entry_id=entry.id, new_status=QueueEntry.Status.DONE)
        entry.refresh_from_db()
        entry.completed_at = now + timedelta(minutes=25)
        entry.save(update_fields=["completed_at"])

        stats = ReportService.get_wait_time_stats(doctor_id=self.doctor.id)

        assert stats["total_completed"] == 1
        assert stats["avg_wait_seconds"] == pytest.approx(600, abs=1)  # 10 minutes
        assert stats["avg_consultation_seconds"] == pytest.approx(900, abs=1)  # 15 minutes

    def test_wait_time_stats_with_no_completed_entries_returns_none(self):
        stats = ReportService.get_wait_time_stats(doctor_id=self.doctor.id)

        assert stats["total_completed"] == 0
        assert stats["avg_wait_seconds"] is None
        assert stats["avg_consultation_seconds"] is None