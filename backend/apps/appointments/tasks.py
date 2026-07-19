"""
Celery tasks for the appointments app — background email
notifications, kept out of the request/response cycle so booking
and status-change endpoints respond instantly regardless of how
long email delivery takes.
"""

import logging

from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_appointment_confirmation_email(self, appointment_id):
    """
    Sends a confirmation email to the patient once their appointment
    is confirmed. Retries up to 3 times, 60 seconds apart, if sending
    fails (e.g. a transient email server issue).
    """
    from .models import Appointment  # local import avoids circular import at module load time

    try:
        appointment = Appointment.objects.select_related("patient", "doctor").get(id=appointment_id)
    except Appointment.DoesNotExist:
        logger.error(f"send_appointment_confirmation_email: appointment {appointment_id} not found.")
        return

    subject = "Your appointment has been confirmed"
    message = (
        f"Hi {appointment.patient.get_full_name()},\n\n"
        f"Your appointment with Dr. {appointment.doctor.get_full_name()} "
        f"on {appointment.appointment_date} at {appointment.start_time} has been confirmed.\n\n"
        f"Please check in at the hospital using your appointment QR code.\n\n"
        f"Thank you."
    )

    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[appointment.patient.email],
            fail_silently=False,
        )
        logger.info(f"Confirmation email sent for appointment {appointment_id}.")
    except Exception as exc:
        logger.warning(f"Failed to send confirmation email for appointment {appointment_id}: {exc}")
        raise self.retry(exc=exc)