"""
Models for patient medical history.
A MedicalRecord represents one entry in a patient's medical
history — e.g. a diagnosis, a note from a consultation, a
prescribed treatment — created by the doctor who saw them.
"""

import uuid
from django.conf import settings
from django.db import models


class MedicalRecord(models.Model):
    """
    One entry in a patient's medical history, authored by a doctor.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="medical_records",
        limit_choices_to={"role": "PATIENT"},
    )
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="authored_records",
        limit_choices_to={"role": "DOCTOR"},
    )
    diagnosis = models.CharField(max_length=255)
    notes = models.TextField(blank=True)
    prescribed_medication = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "medical_records"
        verbose_name = "Medical Record"
        verbose_name_plural = "Medical Records"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["patient", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.patient.get_full_name()} - {self.diagnosis} ({self.created_at.date()})"