"""
Views for the users app.
Views stay intentionally thin — they only handle HTTP request/response
concerns and delegate all actual logic to the service layer (Rule 11).
"""

from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework import status

from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework.throttling import ScopedRateThrottle

from .serializers import (
    UserRegistrationSerializer,
    UserSerializer,
    CustomTokenObtainPairSerializer,
)
from .services import UserRegistrationService


class RegisterView(generics.GenericAPIView):
    """
    Public endpoint for creating a new account (Patient, Doctor,
    or Receptionist — Admin accounts cannot self-register).
    """

    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = UserRegistrationService.register_user(serializer.validated_data)

        return Response(
            UserSerializer(user).data,
            status=status.HTTP_201_CREATED,
        )


class MeView(generics.RetrieveUpdateAPIView):
    """
    Lets an authenticated user view or update their own profile.
    """

    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user





class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Login endpoint — returns access/refresh tokens plus the
    logged-in user's data in one response. Uses a stricter throttle
    scope than general API usage, since login endpoints are common
    brute-force targets.
    """

    serializer_class = CustomTokenObtainPairSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"