from django.urls import path

from .views import MyScheduleListCreateView, MyScheduleDetailView, DoctorAvailableSlotsView

app_name = "doctors"

urlpatterns = [
    path("my-schedule/", MyScheduleListCreateView.as_view(), name="my-schedule-list"),
    path("my-schedule/<uuid:pk>/", MyScheduleDetailView.as_view(), name="my-schedule-detail"),
    path("<uuid:doctor_id>/available-slots/", DoctorAvailableSlotsView.as_view(), name="available-slots"),
]