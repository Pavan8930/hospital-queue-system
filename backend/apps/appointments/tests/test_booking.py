"""
Tests for appointment booking, including the critical double-booking
race condition test using database-level threading.
"""

import threading
import pytest
from datetime import date, time
from django.db import connection, transaction

from apps.users.models import User
from apps.doctors.models import DoctorSchedule
from apps.appointments.models import Appointment
from apps.appointments.services import AppointmentService, AppointmentBookingError


@pytest.mark.django_db
class TestAppointmentBooking:

    def setup_method(self):
        self.doctor = User.objects.create_user(
            email="drbook@test.com", password="TestPass123",
            first_name="Book", last_name="Doctor", role=User.Role.DOCTOR,
        )
        self.patient_a = User.objects.create_user(
            email="booka@test.com", password="TestPass123",
            first_name="Pat", last_name="A", role=User.Role.PATIENT,
        )
        self.patient_b = User.objects.create_user(
            email="bookb@test.com", password="TestPass123",
            first_name="Pat", last_name="B", role=User.Role.PATIENT,
        )
        DoctorSchedule.objects.create(
            doctor=self.doctor,
            day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0),
            end_time=time(10, 0),
            slot_duration_minutes=15,
        )
        self.booking_date = date(2026, 7, 20)  # a Monday

    def test_successful_booking(self):
        appointment = AppointmentService.book_appointment(
            patient_id=self.patient_a.id,
            doctor_id=self.doctor.id,
            appointment_date=self.booking_date,
            start_time=time(9, 0),
            end_time=time(9, 15),
            booked_by=self.patient_a,
        )

        assert appointment.status == Appointment.Status.PENDING
        assert appointment.patient == self.patient_a

    def test_cannot_book_outside_doctor_schedule(self):
        with pytest.raises(AppointmentBookingError, match="not part of this doctor's schedule"):
            AppointmentService.book_appointment(
                patient_id=self.patient_a.id,
                doctor_id=self.doctor.id,
                appointment_date=self.booking_date,
                start_time=time(23, 0),  # doctor doesn't work at 11 PM
                end_time=time(23, 15),
                booked_by=self.patient_a,
            )

    def test_cannot_double_book_same_slot(self):
        AppointmentService.book_appointment(
            patient_id=self.patient_a.id,
            doctor_id=self.doctor.id,
            appointment_date=self.booking_date,
            start_time=time(9, 0),
            end_time=time(9, 15),
            booked_by=self.patient_a,
        )

        with pytest.raises(AppointmentBookingError, match="already been booked"):
            AppointmentService.book_appointment(
                patient_id=self.patient_b.id,
                doctor_id=self.doctor.id,
                appointment_date=self.booking_date,
                start_time=time(9, 0),
                end_time=time(9, 15),
                booked_by=self.patient_b,
            )

    def test_cancelled_slot_becomes_bookable_again(self):
        appointment = AppointmentService.book_appointment(
            patient_id=self.patient_a.id,
            doctor_id=self.doctor.id,
            appointment_date=self.booking_date,
            start_time=time(9, 0),
            end_time=time(9, 15),
            booked_by=self.patient_a,
        )
        AppointmentService.transition_status(
            appointment_id=appointment.id,
            new_status=Appointment.Status.CANCELLED,
            actor=self.patient_a,
        )

        # Patient B should now be able to book the same freed-up slot.
        new_appointment = AppointmentService.book_appointment(
            patient_id=self.patient_b.id,
            doctor_id=self.doctor.id,
            appointment_date=self.booking_date,
            start_time=time(9, 0),
            end_time=time(9, 15),
            booked_by=self.patient_b,
        )
        assert new_appointment.patient == self.patient_b

    def test_invalid_status_transition_rejected(self):
        appointment = AppointmentService.book_appointment(
            patient_id=self.patient_a.id,
            doctor_id=self.doctor.id,
            appointment_date=self.booking_date,
            start_time=time(9, 0),
            end_time=time(9, 15),
            booked_by=self.patient_a,
        )

        # PENDING -> COMPLETED is not a valid direct transition
        # (must go through CONFIRMED first).
        with pytest.raises(AppointmentBookingError, match="Cannot change status"):
            AppointmentService.transition_status(
                appointment_id=appointment.id,
                new_status=Appointment.Status.COMPLETED,
                actor=self.doctor,
            )


class TestConcurrentBooking:
    """
    Simulates two simultaneous requests trying to book the exact
    same slot, using real threads against the test database, to
    prove our select_for_update() + UniqueConstraint actually
    prevents a double-booking under real concurrency — not just
    prevents it when tested sequentially.
    """

    databases = {"default"}

    def test_simultaneous_booking_only_one_succeeds(self, django_db_blocker):
        with django_db_blocker.unblock():
            doctor = User.objects.create_user(
                email="drconcurrent@test.com", password="TestPass123",
                first_name="Con", last_name="Current", role=User.Role.DOCTOR,
            )
            patient_a = User.objects.create_user(
                email="conc_a@test.com", password="TestPass123",
                first_name="A", last_name="Patient", role=User.Role.PATIENT,
            )
            patient_b = User.objects.create_user(
                email="conc_b@test.com", password="TestPass123",
                first_name="B", last_name="Patient", role=User.Role.PATIENT,
            )
            DoctorSchedule.objects.create(
                doctor=doctor,
                day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
                start_time=time(9, 0),
                end_time=time(10, 0),
                slot_duration_minutes=15,
            )

            results = []

            def attempt_booking(patient_id):
                try:
                    AppointmentService.book_appointment(
                        patient_id=patient_id,
                        doctor_id=doctor.id,
                        appointment_date=date(2026, 7, 20),
                        start_time=time(9, 0),
                        end_time=time(9, 15),
                        booked_by=User.objects.get(id=patient_id),
                    )
                    results.append("success")
                except AppointmentBookingError:
                    results.append("failed")
                finally:
                    connection.close()

            thread_a = threading.Thread(target=attempt_booking, args=(patient_a.id,))
            thread_b = threading.Thread(target=attempt_booking, args=(patient_b.id,))

            thread_a.start()
            thread_b.start()
            thread_a.join()
            thread_b.join()

            assert results.count("success") == 1
            assert results.count("failed") == 1
            assert Appointment.objects.filter(doctor=doctor, appointment_date=date(2026, 7, 20)).count() == 1

            # Cleanup since this test manages the transaction manually
            Appointment.objects.all().delete()
            doctor.delete()
            patient_a.delete()
            patient_b.delete()