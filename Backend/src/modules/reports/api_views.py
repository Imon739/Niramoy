"""REST API views for reports app."""
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from config.feature_flags import FeatureTemporarilyUnavailable, has_export_params, is_feature_frozen
from .views import _build_report_data


class WeeklyReportAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if is_feature_frozen('export_reports') and has_export_params(request.query_params):
            raise FeatureTemporarilyUnavailable()
        return Response(_build_report_data(request.user, days=7))


class MonthlyReportAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if is_feature_frozen('export_reports') and has_export_params(request.query_params):
            raise FeatureTemporarilyUnavailable()
        return Response(_build_report_data(request.user, days=30))
