"""
Tests for medical record creation and access control.
These tests specifically verify the privacy/security rules:
- A patient can view their own records, but not another patient's.
- A doctor can create and view records for any patient.
- A receptionist is blocked entirely (not their role's concern).
"""

import pytest
from rest_framework.test import APIClient
from rest_framework import status

from apps.users.models import User
from apps.patients.models import MedicalRecord
from apps.patients.services import MedicalRecordService


@pytest.mark.django_db
class TestMedicalRecordService:

    def setup_method(self):
        self.doctor = User.objects.create_user(
            email="doc@test.com", password="TestPass123",
            first_name="Doc", last_name="Tor", role=User.Role.DOCTOR,
        )
        self.patient = User.objects.create_user(
            email="pat@test.com", password="TestPass123",
            first_name="Pat", last_name="Ient", role=User.Role.PATIENT,
        )

    def test_create_record_links_doctor_and_patient(self):
        record = MedicalRecordService.create_record(
            doctor=self.doctor,
            patient_id=self.patient.id,
            validated_data={"diagnosis": "Common cold", "notes": "Rest advised"},
        )

        assert record.doctor == self.doctor
        assert record.patient == self.patient
        assert record.diagnosis == "Common cold"

    def test_doctor_deletion_preserves_record_with_null_doctor(self):
        record = MedicalRecordService.create_record(
            doctor=self.doctor,
            patient_id=self.patient.id,
            validated_data={"diagnosis": "Flu"},
        )

        self.doctor.delete()
        record.refresh_from_db()

        assert record.doctor is None
        assert record.diagnosis == "Flu"  # record itself survives

    def test_patient_deletion_removes_their_records(self):
        MedicalRecordService.create_record(
            doctor=self.doctor,
            patient_id=self.patient.id,
            validated_data={"diagnosis": "Checkup"},
        )

        self.patient.delete()

        assert MedicalRecord.objects.count() == 0


@pytest.mark.django_db
class TestMedicalRecordAccessControl:

    def setup_method(self):
        self.client = APIClient()

        self.doctor = User.objects.create_user(
            email="doc2@test.com", password="TestPass123",
            first_name="Doc", last_name="Tor", role=User.Role.DOCTOR,
        )
        self.patient_a = User.objects.create_user(
            email="pata@test.com", password="TestPass123",
            first_name="Pat", last_name="A", role=User.Role.PATIENT,
        )
        self.patient_b = User.objects.create_user(
            email="patb@test.com", password="TestPass123",
            first_name="Pat", last_name="B", role=User.Role.PATIENT,
        )
        self.receptionist = User.objects.create_user(
            email="recep@test.com", password="TestPass123",
            first_name="Rec", last_name="Ep", role=User.Role.RECEPTIONIST,
        )

        self.url = f"/api/v1/patients/{self.patient_a.id}/records/"

    def test_doctor_can_create_record_for_patient(self):
        self.client.force_authenticate(user=self.doctor)
        payload = {"diagnosis": "Sprained ankle", "notes": "X-ray clear"}

        response = self.client.post(self.url, payload, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["diagnosis"] == "Sprained ankle"

    def test_patient_cannot_create_own_record(self):
        self.client.force_authenticate(user=self.patient_a)
        payload = {"diagnosis": "Self-diagnosed", "notes": "N/A"}

        response = self.client.post(self.url, payload, format="json")

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_patient_can_view_own_records(self):
        MedicalRecordService.create_record(
            doctor=self.doctor, patient_id=self.patient_a.id,
            validated_data={"diagnosis": "Allergy"},
        )
        self.client.force_authenticate(user=self.patient_a)

        response = self.client.get(self.url)

        assert response.status_code == status.HTTP_200_OK
        assert response.data["count"] == 1
        assert len(response.data["results"]) == 1

    def test_patient_cannot_view_another_patients_records(self):
        MedicalRecordService.create_record(
            doctor=self.doctor, patient_id=self.patient_a.id,
            validated_data={"diagnosis": "Private info"},
        )
        self.client.force_authenticate(user=self.patient_b)

        response = self.client.get(self.url)  # url is patient_a's records

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_receptionist_cannot_view_medical_records(self):
        self.client.force_authenticate(user=self.receptionist)

        response = self.client.get(self.url)

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_doctor_can_view_any_patients_records(self):
        MedicalRecordService.create_record(
            doctor=self.doctor, patient_id=self.patient_a.id,
            validated_data={"diagnosis": "Migraine"},
        )
        self.client.force_authenticate(user=self.doctor)

        response = self.client.get(self.url)

        assert response.status_code == status.HTTP_200_OK