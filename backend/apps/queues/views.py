"""
Views for the queues app. Kept thin per Rule 11.
"""

from datetime import date

from rest_framework import permissions, status as http_status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError, NotFound
from drf_spectacular.utils import extend_schema


from .models import QueueEntry
from .serializers import (
    QueueEntrySerializer,
    AddToQueueSerializer,
    TransitionQueueStatusSerializer,
)
from .services import QueueService, QueueError
from .permissions import CanManageQueue


class AddToQueueView(APIView):
    """
    POST: Add a confirmed appointment to today's queue, generating
    its token number.
    """

    permission_classes = [permissions.IsAuthenticated, CanManageQueue]

    @extend_schema(request=AddToQueueSerializer, responses=QueueEntrySerializer)
    def post(self, request):
        serializer = AddToQueueSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            entry = QueueService.add_to_queue(**serializer.validated_data)
        except QueueError as e:
            raise ValidationError({"detail": str(e)})

        return Response(QueueEntrySerializer(entry).data, status=http_status.HTTP_201_CREATED)


class DoctorQueueView(APIView):
    """
    GET: View a doctor's live queue for a given date (defaults to today).
    """

    permission_classes = [permissions.IsAuthenticated, CanManageQueue]

    def get(self, request, doctor_id):
        queue_date = request.query_params.get("date", date.today().isoformat())
        entries = QueueService.get_doctor_queue(doctor_id=doctor_id, queue_date=queue_date)
        return Response(QueueEntrySerializer(entries, many=True).data)


class NextInQueueView(APIView):
    """
    GET: Returns the next WAITING patient in line for a doctor
    (emergency-first) — powers the "Call Next" action.
    """

    permission_classes = [permissions.IsAuthenticated, CanManageQueue]

    def get(self, request, doctor_id):
        queue_date = request.query_params.get("date", date.today().isoformat())
        entry = QueueService.get_next_in_queue(doctor_id=doctor_id, queue_date=queue_date)

        if entry is None:
            raise NotFound("No patients currently waiting.")

        return Response(QueueEntrySerializer(entry).data)


class TransitionQueueStatusView(APIView):
    """
    PATCH: Change a queue entry's status (call, start, complete, skip).
    """

    permission_classes = [permissions.IsAuthenticated, CanManageQueue]

    @extend_schema(request=TransitionQueueStatusSerializer, responses=QueueEntrySerializer)
    def patch(self, request, pk):
        serializer = TransitionQueueStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            entry = QueueService.transition_status(
                queue_entry_id=pk, new_status=serializer.validated_data["status"]
            )
        except QueueError as e:
            raise ValidationError({"detail": str(e)})

        return Response(QueueEntrySerializer(entry).data)
class MarkEmergencyView(APIView):
    """
    PATCH: Flag an existing queue entry as an emergency, moving it
    ahead of the regular queue.
    """

    permission_classes = [permissions.IsAuthenticated, CanManageQueue]

    def patch(self, request, pk):
        entry = QueueService.mark_emergency(queue_entry_id=pk)
        return Response(QueueEntrySerializer(entry).data)