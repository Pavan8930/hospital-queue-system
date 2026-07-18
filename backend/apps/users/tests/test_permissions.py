"""
Tests for role-based permission classes.
"""

import pytest
from rest_framework.test import APIRequestFactory

from apps.users.models import User
from apps.users.permissions import IsDoctor, IsPatient


@pytest.mark.django_db
class TestRolePermissions:

    def setup_method(self):
        self.factory = APIRequestFactory()

    def _make_user(self, role):
        return User.objects.create_user(
            email=f"{role.lower()}@test.com",
            password="TestPass123",
            first_name="Test",
            last_name="User",
            role=role,
        )

    def test_is_doctor_allows_doctor(self):
        doctor = self._make_user(User.Role.DOCTOR)
        request = self.factory.get("/")
        request.user = doctor

        assert IsDoctor().has_permission(request, None) is True

    def test_is_doctor_blocks_patient(self):
        patient = self._make_user(User.Role.PATIENT)
        request = self.factory.get("/")
        request.user = patient

        assert IsDoctor().has_permission(request, None) is False

    def test_is_patient_blocks_anonymous_user(self):
        from django.contrib.auth.models import AnonymousUser

        request = self.factory.get("/")
        request.user = AnonymousUser()

        assert IsPatient().has_permission(request, None) is False