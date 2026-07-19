"""
Root URL configuration.
Routes requests to the admin site, JWT auth endpoints, and API schema/docs.
Individual app URLs (users, patients, appointments, etc.) will be
included here under /api/v1/ as we build them.
"""

from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import (
    TokenRefreshView,
    TokenVerifyView,
)
from apps.users.views import CustomTokenObtainPairView
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

urlpatterns = [
    path("admin/", admin.site.urls),

    # JWT Authentication endpoints
path("api/token/", CustomTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/token/verify/", TokenVerifyView.as_view(), name="token_verify"),

    # API Schema & Documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),

    # Local app URLs will be included here, e.g.:
    path("api/v1/users/", include("apps.users.urls")),
    path("api/v1/doctors/", include("apps.doctors.urls")),
    path("api/v1/patients/", include("apps.patients.urls")),
    path("api/v1/appointments/", include("apps.appointments.urls")),
    path("api/v1/queue/", include("apps.queues.urls")),
    path("api/v1/reports/", include("apps.reports.urls")),
    # path("api/v1/users/", include("apps.users.urls")),
]