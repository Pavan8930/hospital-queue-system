"""
Tests for appointment list filtering, search, and ordering.
"""

import pytest
from datetime import date, time
from rest_framework.test import APIClient
from rest_framework import status

from apps.users.models import User
from apps.doctors.models import DoctorSchedule
from apps.appointments.models import Appointment
from apps.appointments.services import AppointmentService


@pytest.mark.django_db
class TestAppointmentFiltering:

    def setup_method(self):
        self.client = APIClient()

        self.doctor = User.objects.create_user(
            email="drfilter@test.com", password="TestPass123",
            first_name="Filter", last_name="Doctor", role=User.Role.DOCTOR,
        )
        self.receptionist = User.objects.create_user(
            email="recfilter@test.com", password="TestPass123",
            first_name="Rec", last_name="Filter", role=User.Role.RECEPTIONIST,
        )
        DoctorSchedule.objects.create(
            doctor=self.doctor, day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
            start_time=time(9, 0), end_time=time(10, 0), slot_duration_minutes=15,
        )
        self.booking_date = date(2026, 7, 20)

        self.patient_alice = User.objects.create_user(
            email="alice@test.com", password="TestPass123",
            first_name="Alice", last_name="Anderson", role=User.Role.PATIENT,
        )
        self.patient_bob = User.objects.create_user(
            email="bob@test.com", password="TestPass123",
            first_name="Bob", last_name="Brown", role=User.Role.PATIENT,
        )

        self.appt_alice = AppointmentService.book_appointment(
            patient_id=self.patient_alice.id, doctor_id=self.doctor.id,
            appointment_date=self.booking_date, start_time=time(9, 0),
            end_time=time(9, 15), booked_by=self.patient_alice,
        )
        self.appt_bob = AppointmentService.book_appointment(
            patient_id=self.patient_bob.id, doctor_id=self.doctor.id,
            appointment_date=self.booking_date, start_time=time(9, 15),
            end_time=time(9, 30), booked_by=self.patient_bob,
        )
        AppointmentService.transition_status(
            appointment_id=self.appt_alice.id, new_status=Appointment.Status.CONFIRMED,
            actor=self.doctor,
        )
        # appt_bob stays PENDING

    def test_filter_by_status(self):
        self.client.force_authenticate(user=self.receptionist)

        response = self.client.get("/api/v1/appointments/mine/?status=CONFIRMED")

        assert response.status_code == status.HTTP_200_OK
        results = response.data["results"]
        assert len(results) == 1
        assert results[0]["id"] == str(self.appt_alice.id)

    def test_filter_by_date_range(self):
        self.client.force_authenticate(user=self.receptionist)

        response = self.client.get(
            f"/api/v1/appointments/mine/?date_from={self.booking_date}&date_to={self.booking_date}"
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 2

    def test_search_by_patient_name(self):
        self.client.force_authenticate(user=self.receptionist)

        response = self.client.get("/api/v1/appointments/mine/?search=Alice")

        assert response.status_code == status.HTTP_200_OK
        results = response.data["results"]
        assert len(results) == 1
        assert results[0]["patient_name"] == "Alice Anderson"

    def test_ordering_descending(self):
        self.client.force_authenticate(user=self.receptionist)

        response = self.client.get("/api/v1/appointments/mine/?ordering=-start_time")

        results = response.data["results"]
        assert results[0]["id"] == str(self.appt_bob.id)  # 9:15 comes before 9:00 in descending order
        assert results[1]["id"] == str(self.appt_alice.id)