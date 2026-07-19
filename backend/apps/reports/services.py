"""
Service layer for reports and analytics.
All queries here use database-level aggregation (Count, Avg, and
duration expressions) rather than fetching raw rows into Python and
computing in a loop — this keeps report generation fast even as the
appointments/queue tables grow to thousands of rows, since the
database does the heavy lifting, not Django.
"""

from django.core.cache import cache
from django.db.models import Count, Avg, F, Q, DurationField, ExpressionWrapper
from django.db.models.functions import Extract

from apps.appointments.models import Appointment
from apps.queues.models import QueueEntry
from .models import AuditLog

class ReportService:

    @staticmethod
    def get_daily_summary(*, report_date):
        """
        Returns appointment counts broken down by status, for one day,
        across all doctors. Uses a single aggregate() call with
        conditional Count expressions rather than five separate
        queries, so this hits the database once, not five times.
        Cached for 60 seconds — this report is read far more often
        than the underlying data changes minute-to-minute, and a
        60-second staleness window is acceptable for an operational
        dashboard (not billing/medical data requiring real-time
        accuracy).
        """
        cache_key = f"daily_summary:{report_date.isoformat()}"
        cached = cache.get(cache_key)
        if cached is not None:
            return cached

        queryset = Appointment.objects.filter(appointment_date=report_date)

        counts = queryset.aggregate(
            total=Count("id"),
            pending=Count("id", filter=Q(status=Appointment.Status.PENDING)),
            confirmed=Count("id", filter=Q(status=Appointment.Status.CONFIRMED)),
            completed=Count("id", filter=Q(status=Appointment.Status.COMPLETED)),
            cancelled=Count("id", filter=Q(status=Appointment.Status.CANCELLED)),
            no_show=Count("id", filter=Q(status=Appointment.Status.NO_SHOW)),
        )
        counts["date"] = report_date

        cache.set(cache_key, counts, timeout=60)
        return counts

    @staticmethod
    def get_doctor_load(*, date_from, date_to):
        """
        Returns appointment counts per doctor over a date range,
        ordered busiest first — useful for staffing/scheduling
        decisions. Grouping happens at the database level via
        values().annotate(), not in a Python loop.
        """
        return (
            Appointment.objects.filter(appointment_date__range=(date_from, date_to))
            .values("doctor_id", "doctor__first_name", "doctor__last_name")
            .annotate(appointment_count=Count("id"))
            .order_by("-appointment_count")
        )

    @staticmethod
    def get_wait_time_stats(*, doctor_id=None, report_date=None):
        """
        Computes average wait time (queue entry creation to being
        called) and average consultation duration (called to
        completed), across QueueEntry records — optionally filtered
        by doctor and/or date. Only considers fully DONE entries with
        both timestamps present, since in-progress entries have no
        meaningful duration yet.
        """
        queryset = QueueEntry.objects.filter(
            status=QueueEntry.Status.DONE,
            called_at__isnull=False,
            completed_at__isnull=False,
        )

        if doctor_id:
            queryset = queryset.filter(doctor_id=doctor_id)
        if report_date:
            queryset = queryset.filter(queue_date=report_date)

        wait_duration = ExpressionWrapper(
            F("called_at") - F("created_at"), output_field=DurationField()
        )
        consultation_duration = ExpressionWrapper(
            F("completed_at") - F("started_at"), output_field=DurationField()
        )

        queryset = queryset.annotate(
            wait_duration=wait_duration,
            consultation_duration=consultation_duration,
        )

        result = queryset.aggregate(
            avg_wait_seconds=Avg(Extract("wait_duration", "epoch")),
            avg_consultation_seconds=Avg(Extract("consultation_duration", "epoch")),
            total_completed=Count("id"),
        )
        return result

class AuditLogService:
    """
    Handles writing audit log entries. Kept as a simple, focused
    service so any part of the codebase can log an action with a
    single method call, without duplicating the entry-creation logic.
    """

    @staticmethod
    def log(*, actor, action, target_type, target_id, details=None):
        """
        Records one audit log entry. Never raises — a failure to log
        should never break the actual business operation it's
        recording, so any error here is swallowed after logging it
        to the standard logger instead.
        """
        import logging

        logger = logging.getLogger(__name__)

        try:
            AuditLog.objects.create(
                actor=actor,
                action=action,
                target_type=target_type,
                target_id=target_id,
                details=details or {},
            )
        except Exception as exc:
            logger.error(f"Failed to write audit log for action={action}, target={target_id}: {exc}")