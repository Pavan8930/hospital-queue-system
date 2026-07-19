"""
Tests for marking a queue entry as an emergency.
"""

import pytest
from datetime import date, time

from apps.users.models import User
from apps.doctors.models import DoctorSchedule
from apps.appointments.models import Appointment
from apps.appointments.services import AppointmentService
from apps.queues.services import QueueService


@pytest.mark.django_db
class TestMarkEmergency:

    def setup_method(self):
        self.doctor = User.objects.create_user(
            email="dremerg@test.com", password="TestPass123",
            first_name="Emerg", last_name="Doctor", role=User.Role.DOCTOR,
        )
        DoctorSchedule.objects.create(
            doctor=self.doctor, day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0), end_time=time(10, 0), slot_duration_minutes=15,
        )
        self.booking_date = date(2026, 7, 20)

    def _confirmed_appointment(self, email, start_time):
        patient = User.objects.create_user(
            email=email, password="TestPass123",
            first_name="P", last_name="Atient", role=User.Role.PATIENT,
        )
        appt = AppointmentService.book_appointment(
            patient_id=patient.id, doctor_id=self.doctor.id,
            appointment_date=self.booking_date, start_time=start_time,
            end_time=time(start_time.hour, start_time.minute + 15) if start_time.minute < 45 else time(start_time.hour + 1, 0),
            booked_by=patient,
        )
        AppointmentService.transition_status(
            appointment_id=appt.id, new_status=Appointment.Status.CONFIRMED, actor=self.doctor,
        )
        return appt

    def test_marking_emergency_reorders_queue(self):
        appt1 = self._confirmed_appointment("e1@test.com", time(9, 0))
        appt2 = self._confirmed_appointment("e2@test.com", time(9, 15))

        entry1 = QueueService.add_to_queue(appointment_id=appt1.id)
        entry2 = QueueService.add_to_queue(appointment_id=appt2.id)

        assert entry2.is_emergency is False

        QueueService.mark_emergency(queue_entry_id=entry2.id)

        queue = list(QueueService.get_doctor_queue(doctor_id=self.doctor.id, queue_date=self.booking_date))
        assert queue[0].id == entry2.id  # now first, despite higher token number