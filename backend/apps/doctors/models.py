"""
Models for doctor availability and scheduling.
A DoctorSchedule represents a recurring weekly time block during
which a doctor is available — appointments (built in a later phase)
will be booked against these blocks.
"""

import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class DoctorSchedule(models.Model):
    """
    A recurring weekly availability block for a doctor.
    e.g. Dr. Smith, Monday, 09:00-13:00, 15-minute slots.
    """

    class DayOfWeek(models.IntegerChoices):
        MONDAY = 0, "Monday"
        TUESDAY = 1, "Tuesday"
        WEDNESDAY = 2, "Wednesday"
        THURSDAY = 3, "Thursday"
        FRIDAY = 4, "Friday"
        SATURDAY = 5, "Saturday"
        SUNDAY = 6, "Sunday"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="schedules",
        limit_choices_to={"role": "DOCTOR"},
    )
    day_of_week = models.IntegerField(choices=DayOfWeek.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_duration_minutes = models.PositiveIntegerField(default=15)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "doctor_schedules"
        verbose_name = "Doctor Schedule"
        verbose_name_plural = "Doctor Schedules"
        ordering = ["day_of_week", "start_time"]
        indexes = [
            models.Index(fields=["doctor", "day_of_week"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "day_of_week", "start_time", "end_time"],
                name="unique_doctor_schedule_block",
            )
        ]

    def __str__(self):
        return f"{self.doctor.get_full_name()} - {self.get_day_of_week_display()} {self.start_time}-{self.end_time}"

    def clean(self):
        if self.start_time >= self.end_time:
            raise ValidationError("start_time must be before end_time.")
        if self.doctor.role != "DOCTOR":
            raise ValidationError("Schedules can only be assigned to users with the DOCTOR role.")