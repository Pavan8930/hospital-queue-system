"""
Models for the live queue system.
A QueueEntry represents one patient's position in a specific
doctor's queue for a specific day, identified by a sequential
token number scoped to that doctor+date combination.
"""

import uuid
from django.conf import settings
from django.db import models

from apps.appointments.models import Appointment


class QueueEntry(models.Model):
    """
    One patient's position in a doctor's daily queue.
    """

    class Status(models.TextChoices):
        WAITING = "WAITING", "Waiting"
        CALLED = "CALLED", "Called"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        DONE = "DONE", "Done"
        SKIPPED = "SKIPPED", "Skipped"

    VALID_TRANSITIONS = {
        Status.WAITING: {Status.CALLED, Status.SKIPPED},
        Status.CALLED: {Status.IN_PROGRESS, Status.SKIPPED, Status.WAITING},
        Status.IN_PROGRESS: {Status.DONE},
        Status.DONE: set(),
        Status.SKIPPED: {Status.WAITING},
    }

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    appointment = models.OneToOneField(
        Appointment, on_delete=models.CASCADE, related_name="queue_entry"
    )
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="queue_entries"
    )
    queue_date = models.DateField()
    token_number = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.WAITING)
    is_emergency = models.BooleanField(default=False)

    called_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "queue_entries"
        verbose_name = "Queue Entry"
        verbose_name_plural = "Queue Entries"
        ordering = ["-is_emergency", "token_number"]
        indexes = [
            models.Index(fields=["doctor", "queue_date", "status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "queue_date", "token_number"],
                name="unique_token_per_doctor_per_day",
            )
        ]

    def __str__(self):
        return f"Token #{self.token_number} - Dr. {self.doctor.get_full_name()} ({self.queue_date})"

    def can_transition_to(self, new_status: str) -> bool:
        return new_status in self.VALID_TRANSITIONS.get(self.status, set())