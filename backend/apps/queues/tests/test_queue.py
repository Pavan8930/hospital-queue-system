"""
Tests for queue token generation and status transitions.
"""

import pytest
from datetime import date, time, datetime, timedelta

from apps.users.models import User
from apps.doctors.models import DoctorSchedule
from apps.appointments.models import Appointment
from apps.appointments.services import AppointmentService
from apps.queues.models import QueueEntry
from apps.queues.services import QueueService, QueueError


@pytest.mark.django_db
class TestQueueService:

    def setup_method(self):
        self.doctor = User.objects.create_user(
            email="drqueue@test.com", password="TestPass123",
            first_name="Queue", last_name="Doctor", role=User.Role.DOCTOR,
        )
        DoctorSchedule.objects.create(
            doctor=self.doctor, day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0), end_time=time(10, 0), slot_duration_minutes=15,
        )
        self.booking_date = date(2026, 7, 20)  # Monday


    def _make_confirmed_appointment(self, email, start_time):
        patient = User.objects.create_user(
            email=email, password="TestPass123",
            first_name="P", last_name="Atient", role=User.Role.PATIENT,
        )
        end_time = (datetime.combine(self.booking_date, start_time) + timedelta(minutes=15)).time()
        appointment = AppointmentService.book_appointment(
             patient_id=patient.id, doctor_id=self.doctor.id,
            appointment_date=self.booking_date, start_time=start_time,
            end_time=end_time,
            booked_by=patient,
        )
        AppointmentService.transition_status(
            appointment_id=appointment.id, new_status=Appointment.Status.CONFIRMED, actor=self.doctor,
        )
        return appointment

    def test_tokens_assigned_sequentially(self):
        appt1 = self._make_confirmed_appointment("q1@test.com", time(9, 0))
        appt2 = self._make_confirmed_appointment("q2@test.com", time(9, 15))

        entry1 = QueueService.add_to_queue(appointment_id=appt1.id)
        entry2 = QueueService.add_to_queue(appointment_id=appt2.id)

        assert entry1.token_number == 1
        assert entry2.token_number == 2

    def test_cannot_queue_unconfirmed_appointment(self):
        patient = User.objects.create_user(
            email="unconfirmed@test.com", password="TestPass123",
            first_name="U", last_name="N", role=User.Role.PATIENT,
        )
        appointment = AppointmentService.book_appointment(
            patient_id=patient.id, doctor_id=self.doctor.id,
            appointment_date=self.booking_date, start_time=time(9, 30),
            end_time=time(9, 45), booked_by=patient,
        )  # left as PENDING, never confirmed

        with pytest.raises(QueueError, match="Only confirmed appointments"):
            QueueService.add_to_queue(appointment_id=appointment.id)

    def test_cannot_queue_same_appointment_twice(self):
        appt = self._make_confirmed_appointment("q3@test.com", time(9, 45))
        QueueService.add_to_queue(appointment_id=appt.id)

        with pytest.raises(QueueError, match="already has a queue entry"):
            QueueService.add_to_queue(appointment_id=appt.id)

    def test_emergency_entry_ordered_first(self):
        appt1 = self._make_confirmed_appointment("q4@test.com", time(9, 0))
        appt2 = self._make_confirmed_appointment("q5@test.com", time(9, 15))

        QueueService.add_to_queue(appointment_id=appt1.id, is_emergency=False)
        QueueService.add_to_queue(appointment_id=appt2.id, is_emergency=True)

        queue = list(QueueService.get_doctor_queue(doctor_id=self.doctor.id, queue_date=self.booking_date))

        assert queue[0].is_emergency is True  # emergency entry appears first despite higher token number

    def test_get_next_in_queue_skips_non_waiting_entries(self):
        appt1 = self._make_confirmed_appointment("q6@test.com", time(9, 0))
        appt2 = self._make_confirmed_appointment("q7@test.com", time(9, 15))

        entry1 = QueueService.add_to_queue(appointment_id=appt1.id)
        QueueService.add_to_queue(appointment_id=appt2.id)

        QueueService.transition_status(queue_entry_id=entry1.id, new_status=QueueEntry.Status.CALLED)

        next_entry = QueueService.get_next_in_queue(doctor_id=self.doctor.id, queue_date=self.booking_date)

        assert next_entry.token_number == 2  # token 1 is now CALLED, not WAITING

    def test_invalid_queue_transition_rejected(self):
        appt = self._make_confirmed_appointment("q8@test.com", time(9, 30))
        entry = QueueService.add_to_queue(appointment_id=appt.id)

        with pytest.raises(QueueError, match="Cannot change status"):
            QueueService.transition_status(queue_entry_id=entry.id, new_status=QueueEntry.Status.DONE)
            # WAITING -> DONE is not a valid direct transitioncd backend