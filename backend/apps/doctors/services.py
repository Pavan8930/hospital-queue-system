"""
Service layer for doctor scheduling.
Contains the logic for turning a recurring weekly schedule into
concrete, bookable time slots for a specific calendar date.
"""

from datetime import datetime, timedelta

from .models import DoctorSchedule


class DoctorAvailabilityService:
    """
    Computes available appointment slots for a doctor on a given date.
    """

    @staticmethod
    def get_slots_for_date(doctor_id, target_date):
        """
        Returns a list of (start_time, end_time) tuples representing
        bookable slots for the given doctor on the given date, based
        on their recurring weekly schedule for that day of the week.

        Note: this does NOT yet exclude already-booked appointments —
        that exclusion will be added once the appointments app exists
        in Phase 4, where booked slots get subtracted from this list.
        """
        day_of_week = target_date.weekday()  # Monday=0 ... Sunday=6

        schedules = DoctorSchedule.objects.filter(
            doctor_id=doctor_id,
            day_of_week=day_of_week,
            is_active=True,
        )

        slots = []
        for schedule in schedules:
            current = datetime.combine(target_date, schedule.start_time)
            end = datetime.combine(target_date, schedule.end_time)
            delta = timedelta(minutes=schedule.slot_duration_minutes)

            while current + delta <= end:
                slot_end = current + delta
                slots.append((current.time(), slot_end.time()))
                current = slot_end

        return slots