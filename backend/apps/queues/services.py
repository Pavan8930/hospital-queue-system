"""
Service layer for the live queue.
Handles token generation and moving patients through queue statuses,
with the same concurrency-safety principles used in appointments.
"""

import json

from django.db import transaction
from django.utils import timezone
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from rest_framework.renderers import JSONRenderer

from apps.appointments.models import Appointment
from .models import QueueEntry
from .serializers import QueueEntrySerializer

def _broadcast_queue_update(entry: QueueEntry):
    """
    Sends the updated queue entry to all clients currently watching
    this doctor's queue for this date, over the WebSocket group.

    We render through DRF's JSONRenderer first, then parse back into
    a plain dict — this converts DRF-specific types (UUID, Decimal,
    date/time objects) into plain JSON-safe primitives (strings,
    numbers), which Channels' Redis layer serializer requires, since
    it has no awareness of Django/DRF-specific types the way DRF's
    own HTTP response renderer does.
    """
    channel_layer = get_channel_layer()
    group_name = f"queue_{entry.doctor_id}_{entry.queue_date}"

    serialized_data = QueueEntrySerializer(entry).data
    json_safe_data = json.loads(JSONRenderer().render(serialized_data))

    async_to_sync(channel_layer.group_send)(
        group_name,
        {
            "type": "queue.update",
            "data": json_safe_data,
        },
    )
class QueueError(Exception):
    """Raised when a queue operation cannot be completed for a business reason."""
    pass


class QueueService:

    @staticmethod
    @transaction.atomic
    def add_to_queue(*, appointment_id, is_emergency=False):
        """
        Creates a queue entry for a CONFIRMED appointment, assigning
        the next available token number for that doctor+date.
        Locks existing entries for the same doctor+date to prevent
        two simultaneous check-ins from getting the same token number.
        """
        appointment = Appointment.objects.select_related("doctor").get(id=appointment_id)

        if appointment.status != Appointment.Status.CONFIRMED:
            raise QueueError("Only confirmed appointments can be added to the queue.")

        if hasattr(appointment, "queue_entry"):
            raise QueueError("This appointment already has a queue entry.")

        existing_entries = QueueEntry.objects.select_for_update().filter(
            doctor=appointment.doctor,
            queue_date=appointment.appointment_date,
        )
        next_token = existing_entries.count() + 1

        entry = QueueEntry.objects.create(
            appointment=appointment,
            doctor=appointment.doctor,
            queue_date=appointment.appointment_date,
            token_number=next_token,
            is_emergency=is_emergency,
        )
        _broadcast_queue_update(entry)
        return entry

    @staticmethod
    def get_doctor_queue(*, doctor_id, queue_date):
        """
        Returns today's (or a given date's) queue for a doctor,
        emergency entries first, then by token number.
        """
        return QueueEntry.objects.filter(
            doctor_id=doctor_id, queue_date=queue_date
        ).exclude(status=QueueEntry.Status.DONE).select_related("appointment__patient")

    @staticmethod
    @transaction.atomic
    def transition_status(*, queue_entry_id, new_status):
        entry = QueueEntry.objects.select_for_update().get(id=queue_entry_id)

        if not entry.can_transition_to(new_status):
            raise QueueError(f"Cannot change status from {entry.status} to {new_status}.")

        entry.status = new_status
        now = timezone.now()
        if new_status == QueueEntry.Status.CALLED:
            entry.called_at = now
        elif new_status == QueueEntry.Status.IN_PROGRESS:
            entry.started_at = now
        elif new_status == QueueEntry.Status.DONE:
            entry.completed_at = now

        entry.save()
        _broadcast_queue_update(entry)
        return entry

    @staticmethod
    @transaction.atomic
    def mark_emergency(*, queue_entry_id):
        """
        Flags an existing queue entry as an emergency, immediately
        re-prioritizing it ahead of non-emergency entries (enforced
        by the model's default ordering) and broadcasting the change.
        """
        entry = QueueEntry.objects.select_for_update().get(id=queue_entry_id)
        entry.is_emergency = True
        entry.save(update_fields=["is_emergency", "updated_at"])
        _broadcast_queue_update(entry)
        return entry

    @staticmethod
    def get_next_in_queue(*, doctor_id, queue_date):
        """
        Returns the next WAITING entry in line (emergency-first,
        then lowest token number) — used by the "call next patient"
        action on a doctor's dashboard.
        """
        return QueueEntry.objects.filter(
            doctor_id=doctor_id,
            queue_date=queue_date,
            status=QueueEntry.Status.WAITING,
        ).order_by("-is_emergency", "token_number").first()