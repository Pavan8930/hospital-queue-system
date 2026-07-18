"""
Tests for doctor schedule creation and slot computation.
"""

import pytest
from datetime import date, time

from apps.users.models import User
from apps.doctors.models import DoctorSchedule
from apps.doctors.services import DoctorAvailabilityService


@pytest.mark.django_db
class TestDoctorAvailabilityService:

    def setup_method(self):
        self.doctor = User.objects.create_user(
            email="drtest@test.com",
            password="TestPass123",
            first_name="Test",
            last_name="Doctor",
            role=User.Role.DOCTOR,
        )

    def test_generates_correct_number_of_slots(self):
        # Monday, 09:00-10:00, 15-min slots -> should produce 4 slots
        DoctorSchedule.objects.create(
            doctor=self.doctor,
            day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0),
            end_time=time(10, 0),
            slot_duration_minutes=15,
        )

        # 2026-07-20 is a Monday
        slots = DoctorAvailabilityService.get_slots_for_date(
            doctor_id=self.doctor.id, target_date=date(2026, 7, 20)
        )

        assert len(slots) == 4
        assert slots[0] == (time(9, 0), time(9, 15))
        assert slots[-1] == (time(9, 45), time(10, 0))

    def test_no_slots_on_day_with_no_schedule(self):
        DoctorSchedule.objects.create(
            doctor=self.doctor,
            day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0),
            end_time=time(10, 0),
        )

        # 2026-07-21 is a Tuesday — no schedule exists for this day
        slots = DoctorAvailabilityService.get_slots_for_date(
            doctor_id=self.doctor.id, target_date=date(2026, 7, 21)
        )

        assert slots == []

    def test_inactive_schedule_produces_no_slots(self):
        DoctorSchedule.objects.create(
            doctor=self.doctor,
            day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0),
            end_time=time(10, 0),
            is_active=False,
        )

        slots = DoctorAvailabilityService.get_slots_for_date(
            doctor_id=self.doctor.id, target_date=date(2026, 7, 20)
        )

        assert slots == []