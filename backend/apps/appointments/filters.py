"""
Filtering for the appointments list endpoint.
"""

import django_filters

from .models import Appointment


class AppointmentFilter(django_filters.FilterSet):
    status = django_filters.ChoiceFilter(choices=Appointment.Status.choices)
    date_from = django_filters.DateFilter(field_name="appointment_date", lookup_expr="gte")
    date_to = django_filters.DateFilter(field_name="appointment_date", lookup_expr="lte")
    doctor = django_filters.UUIDFilter(field_name="doctor__id")

    class Meta:
        model = Appointment
        fields = ["status", "doctor"]