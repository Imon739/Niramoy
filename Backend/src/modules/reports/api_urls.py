"""REST API URL routing for reports."""
from django.urls import path
from . import api_views

urlpatterns = [
    path('reports/weekly/', api_views.WeeklyReportAPIView.as_view(), name='api-reports-weekly'),
    path('reports/monthly/', api_views.MonthlyReportAPIView.as_view(), name='api-reports-monthly'),
]
