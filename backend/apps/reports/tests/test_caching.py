"""
Tests proving the daily summary report is actually cached — the
second call should not hit the database again.
"""

import pytest
from datetime import date, time

from django.core.cache import cache

from apps.users.models import User
from apps.doctors.models import DoctorSchedule
from apps.appointments.services import AppointmentService
from apps.reports.services import ReportService


@pytest.fixture(autouse=True)
def clear_cache():
    """Ensures no cached data leaks between tests."""
    cache.clear()
    yield
    cache.clear()


@pytest.mark.django_db
class TestDailySummaryCaching:

    def setup_method(self):
        self.doctor = User.objects.create_user(
            email="drcache@test.com", password="TestPass123",
            first_name="Cache", last_name="Doctor", role=User.Role.DOCTOR,
        )
        self.patient = User.objects.create_user(
            email="patcache@test.com", password="TestPass123",
            first_name="Cache", last_name="Patient", role=User.Role.PATIENT,
        )
        DoctorSchedule.objects.create(
            doctor=self.doctor, day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0), end_time=time(10, 0), slot_duration_minutes=15,
        )
        self.report_date = date(2026, 7, 20)

    def test_second_call_does_not_hit_database(self, django_assert_num_queries):
        AppointmentService.book_appointment(
            patient_id=self.patient.id, doctor_id=self.doctor.id,
            appointment_date=self.report_date, start_time=time(9, 0),
            end_time=time(9, 15), booked_by=self.patient,
        )

        # First call: expect a real database query.
        with django_assert_num_queries(1):
            first_result = ReportService.get_daily_summary(report_date=self.report_date)

        # Second call: should be served entirely from cache, zero queries.
        with django_assert_num_queries(0):
            second_result = ReportService.get_daily_summary(report_date=self.report_date)

        assert first_result == second_result

    def test_different_dates_are_cached_separately(self):
        result_a = ReportService.get_daily_summary(report_date=date(2026, 7, 20))
        result_b = ReportService.get_daily_summary(report_date=date(2026, 7, 27))

        # Both should be independently correct (both empty, but from
        # genuinely separate cache keys, not one overwriting the other).
        assert result_a["date"] == date(2026, 7, 20)
        assert result_b["date"] == date(2026, 7, 27)