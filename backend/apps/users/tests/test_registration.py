"""
Tests for the user registration flow — covering both the service
layer (business logic) and the API endpoint (HTTP layer) separately,
so a failure immediately tells us which layer broke.
"""

import pytest
from rest_framework.test import APIClient
from rest_framework import status

from apps.users.models import User, DoctorProfile, PatientProfile
from apps.users.services import UserRegistrationService


@pytest.mark.django_db
class TestUserRegistrationService:
    """
    Tests the service layer directly — no HTTP involved.
    """

    def test_register_patient_creates_user_and_profile(self):
        validated_data = {
            "email": "patient@test.com",
            "first_name": "Jane",
            "last_name": "Doe",
            "phone_number": "1234567890",
            "role": User.Role.PATIENT,
            "password": "TestPass123",
            "password_confirm": "TestPass123",
        }

        user = UserRegistrationService.register_user(validated_data)

        assert user.email == "patient@test.com"
        assert user.role == User.Role.PATIENT
        assert PatientProfile.objects.filter(user=user).exists()

    def test_register_doctor_creates_doctor_profile_not_patient_profile(self):
        validated_data = {
            "email": "doctor@test.com",
            "first_name": "John",
            "last_name": "Smith",
            "phone_number": "1234567890",
            "role": User.Role.DOCTOR,
            "password": "TestPass123",
            "password_confirm": "TestPass123",
        }

        user = UserRegistrationService.register_user(validated_data)

        assert DoctorProfile.objects.filter(user=user).exists()
        assert not PatientProfile.objects.filter(user=user).exists()

    def test_password_is_hashed_not_stored_in_plaintext(self):
        validated_data = {
            "email": "security@test.com",
            "first_name": "Sec",
            "last_name": "Test",
            "phone_number": "1234567890",
            "role": User.Role.PATIENT,
            "password": "TestPass123",
            "password_confirm": "TestPass123",
        }

        user = UserRegistrationService.register_user(validated_data)

        assert user.password != "TestPass123"
        assert user.check_password("TestPass123") is True


@pytest.mark.django_db
class TestRegistrationEndpoint:
    """
    Tests the actual HTTP API endpoint — covers request/response
    behavior, status codes, and validation errors.
    """

    def setup_method(self):
        self.client = APIClient()
        self.url = "/api/v1/users/register/"

    def test_successful_registration_returns_201(self):
        payload = {
            "email": "newpatient@test.com",
            "first_name": "New",
            "last_name": "Patient",
            "phone_number": "1234567890",
            "role": "PATIENT",
            "password": "TestPass123",
            "password_confirm": "TestPass123",
        }

        response = self.client.post(self.url, payload, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["email"] == "newpatient@test.com"
        assert "password" not in response.data

    def test_mismatched_passwords_returns_400(self):
        payload = {
            "email": "mismatch@test.com",
            "first_name": "Mis",
            "last_name": "Match",
            "phone_number": "1234567890",
            "role": "PATIENT",
            "password": "TestPass123",
            "password_confirm": "DifferentPass456",
        }

        response = self.client.post(self.url, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "password_confirm" in response.data

    def test_cannot_self_register_as_admin(self):
        payload = {
            "email": "wannabeadmin@test.com",
            "first_name": "Sneaky",
            "last_name": "User",
            "phone_number": "1234567890",
            "role": "ADMIN",
            "password": "TestPass123",
            "password_confirm": "TestPass123",
        }

        response = self.client.post(self.url, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_duplicate_email_returns_400(self):
        payload = {
            "email": "duplicate@test.com",
            "first_name": "First",
            "last_name": "User",
            "phone_number": "1234567890",
            "role": "PATIENT",
            "password": "TestPass123",
            "password_confirm": "TestPass123",
        }

        self.client.post(self.url, payload, format="json")
        response = self.client.post(self.url, payload, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST