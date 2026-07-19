from django.urls import path

from .views import (
    AddToQueueView,
    DoctorQueueView,
    NextInQueueView,
    TransitionQueueStatusView,
    MarkEmergencyView,
)

app_name = "queues"

urlpatterns = [
    path("add/", AddToQueueView.as_view(), name="add"),
    path("doctor/<uuid:doctor_id>/", DoctorQueueView.as_view(), name="doctor-queue"),
    path("doctor/<uuid:doctor_id>/next/", NextInQueueView.as_view(), name="next"),
    path("<uuid:pk>/status/", TransitionQueueStatusView.as_view(), name="status"),
    path("<uuid:pk>/emergency/", MarkEmergencyView.as_view(), name="emergency"),
]