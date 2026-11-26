"""REST API views for reports app."""
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .views import _build_report_data


class WeeklyReportAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_build_report_data(request.user, days=7))


class MonthlyReportAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(_build_report_data(request.user, days=30))
