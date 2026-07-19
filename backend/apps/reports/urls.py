from django.urls import path

from .views import DailySummaryView, DoctorLoadView, WaitTimeStatsView

app_name = "reports"

urlpatterns = [
    path("daily-summary/", DailySummaryView.as_view(), name="daily-summary"),
    path("doctor-load/", DoctorLoadView.as_view(), name="doctor-load"),
    path("wait-times/", WaitTimeStatsView.as_view(), name="wait-times"),
]