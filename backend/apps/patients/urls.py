from django.urls import path

from .views import PatientMedicalRecordListCreateView

app_name = "patients"

urlpatterns = [
    path(
        "<uuid:patient_id>/records/",
        PatientMedicalRecordListCreateView.as_view(),
        name="medical-records",
    ),
]