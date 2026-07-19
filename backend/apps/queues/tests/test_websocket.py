"""
Tests for the live queue WebSocket consumer — proves a connected
client actually receives a broadcast when a queue entry is created.
"""

import pytest
from datetime import date, time
from channels.testing import WebsocketCommunicator
from rest_framework_simplejwt.tokens import AccessToken

from config.asgi import application
from apps.users.models import User
from apps.doctors.models import DoctorSchedule
from apps.appointments.services import AppointmentService
from apps.appointments.models import Appointment
from apps.queues.services import QueueService


@pytest.mark.django_db(transaction=True)
class TestQueueWebSocket:

    async def test_connected_client_receives_queue_update(self):
        # Setup must run in a sync-safe context since it uses the ORM.
        from channels.db import database_sync_to_async

        @database_sync_to_async
        def setup_data():
            doctor = User.objects.create_user(
                email="drws@test.com", password="TestPass123",
                first_name="WS", last_name="Doctor", role=User.Role.DOCTOR,
            )
            patient = User.objects.create_user(
                email="patws@test.com", password="TestPass123",
                first_name="WS", last_name="Patient", role=User.Role.PATIENT,
            )
            DoctorSchedule.objects.create(
                doctor=doctor, day_of_week=DoctorSchedule.DayOfWeek.MONDAY,
                start_time=time(9, 0), end_time=time(10, 0), slot_duration_minutes=15,
            )
            booking_date = date(2026, 7, 20)  # Monday
            appointment = AppointmentService.book_appointment(
                patient_id=patient.id, doctor_id=doctor.id,
                appointment_date=booking_date, start_time=time(9, 0),
                end_time=time(9, 15), booked_by=patient,
            )
            AppointmentService.transition_status(
                appointment_id=appointment.id, new_status=Appointment.Status.CONFIRMED, actor=doctor,
            )
            token = str(AccessToken.for_user(doctor))
            return doctor, appointment, booking_date, token

        doctor, appointment, booking_date, token = await setup_data()

        communicator = WebsocketCommunicator(
            application,
            f"/ws/queue/{doctor.id}/{booking_date}/?token={token}",
        )
        connected, _ = await communicator.connect()
        assert connected is True

        @database_sync_to_async
        def add_to_queue():
            return QueueService.add_to_queue(appointment_id=appointment.id)

        await add_to_queue()

        response = await communicator.receive_json_from(timeout=5)

        assert response["token_number"] == 1
        assert response["status"] == "WAITING"

        await communicator.disconnect()

    async def test_unauthenticated_connection_is_rejected(self):
        communicator = WebsocketCommunicator(
            application,
            "/ws/queue/00000000-0000-0000-0000-000000000000/2026-07-20/",
        )
        connected, subprotocol = await communicator.connect()

        assert connected is False