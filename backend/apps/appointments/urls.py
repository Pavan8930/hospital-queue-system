from django.urls import path

from .views import (
    BookAppointmentView,
    MyAppointmentsListView,
    AppointmentDetailView,
    TransitionAppointmentStatusView,
)

app_name = "appointments"

urlpatterns = [
    path("book/", BookAppointmentView.as_view(), name="book"),
    path("mine/", MyAppointmentsListView.as_view(), name="mine"),
    path("<uuid:pk>/", AppointmentDetailView.as_view(), name="detail"),
    path("<uuid:pk>/status/", TransitionAppointmentStatusView.as_view(), name="status"),
]