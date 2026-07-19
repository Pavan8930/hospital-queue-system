"""
Views for the reports app. Kept thin — all aggregation logic lives
in the service layer (Rule 11).
"""

from datetime import date as date_cls

from rest_framework import permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes

from .serializers import (
    DailySummarySerializer,
    DoctorLoadSerializer,
    WaitTimeStatsSerializer,
    DateQuerySerializer,
    DateRangeQuerySerializer,
    WaitTimeQuerySerializer,
)
from .services import ReportService
from .permissions import CanViewReports


class DailySummaryView(APIView):
    """
    GET: Appointment counts by status for a given day (defaults to today).
    """

    permission_classes = [permissions.IsAuthenticated, CanViewReports]

    @extend_schema(
        parameters=[
            OpenApiParameter(name="date", type=OpenApiTypes.DATE, location=OpenApiParameter.QUERY, required=False)
        ],
        responses=DailySummarySerializer,
    )
    def get(self, request):
        query = DateQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        report_date = query.validated_data.get("date", date_cls.today())

        data = ReportService.get_daily_summary(report_date=report_date)
        return Response(DailySummarySerializer(data).data)


class DoctorLoadView(APIView):
    """
    GET: Appointment counts per doctor over a date range.
    """

    permission_classes = [permissions.IsAuthenticated, CanViewReports]

    @extend_schema(
        parameters=[
            OpenApiParameter(name="date_from", type=OpenApiTypes.DATE, location=OpenApiParameter.QUERY, required=True),
            OpenApiParameter(name="date_to", type=OpenApiTypes.DATE, location=OpenApiParameter.QUERY, required=True),
        ],
        responses=DoctorLoadSerializer(many=True),
    )
    def get(self, request):
        query = DateRangeQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)

        data = ReportService.get_doctor_load(**query.validated_data)
        return Response(DoctorLoadSerializer(data, many=True).data)


class WaitTimeStatsView(APIView):
    """
    GET: Average wait time and consultation duration, optionally
    filtered by doctor and/or date.
    """

    permission_classes = [permissions.IsAuthenticated, CanViewReports]

    @extend_schema(
        parameters=[
            OpenApiParameter(name="doctor_id", type=OpenApiTypes.UUID, location=OpenApiParameter.QUERY, required=False),
            OpenApiParameter(name="date", type=OpenApiTypes.DATE, location=OpenApiParameter.QUERY, required=False),
        ],
        responses=WaitTimeStatsSerializer,
    )
    def get(self, request):
        query = WaitTimeQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)

        data = ReportService.get_wait_time_stats(**query.validated_data)
        return Response(WaitTimeStatsSerializer(data).data)