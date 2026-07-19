"""
Audit logging model. Records significant actions taken across the
system (who did what, to what, when) for accountability and
traceability — important in a hospital context where actions like
cancelling an appointment or confirming a check-in need a clear trail.
"""

import uuid
from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """
    An immutable record of one significant action taken by a user.
    Records are never updated or deleted — only ever created.
    """

    class Action(models.TextChoices):
        APPOINTMENT_BOOKED = "APPOINTMENT_BOOKED", "Appointment Booked"
        APPOINTMENT_STATUS_CHANGED = "APPOINTMENT_STATUS_CHANGED", "Appointment Status Changed"
        PATIENT_CHECKED_IN = "PATIENT_CHECKED_IN", "Patient Checked In"
        QUEUE_STATUS_CHANGED = "QUEUE_STATUS_CHANGED", "Queue Status Changed"
        MEDICAL_RECORD_CREATED = "MEDICAL_RECORD_CREATED", "Medical Record Created"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="audit_logs",
        help_text="The user who performed this action.",
    )
    action = models.CharField(max_length=50, choices=Action.choices)
    target_type = models.CharField(max_length=50, help_text="e.g. 'Appointment', 'QueueEntry'")
    target_id = models.UUIDField()
    details = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "audit_logs"
        verbose_name = "Audit Log"
        verbose_name_plural = "Audit Logs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["actor", "-created_at"]),
            models.Index(fields=["target_type", "target_id"]),
            models.Index(fields=["action"]),
        ]

    def __str__(self):
        actor_name = self.actor.get_full_name() if self.actor else "Unknown"
        return f"{actor_name} - {self.get_action_display()} - {self.created_at}"