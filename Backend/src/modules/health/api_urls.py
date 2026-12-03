"""REST API URL routing for health."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import api_views

router = DefaultRouter()
router.register(r'foods', api_views.FoodViewSet, basename='api-foods')
router.register(r'meals', api_views.MealEntryViewSet, basename='api-meals')
router.register(r'water', api_views.WaterIntakeViewSet, basename='api-water')
router.register(r'sleep', api_views.SleepRecordViewSet, basename='api-sleep')
router.register(r'weight', api_views.WeightRecordViewSet, basename='api-weight')

urlpatterns = [
    path('dashboard/summary/', api_views.DashboardSummaryAPIView.as_view(), name='api-dashboard-summary'),
    path('dashboard/overview/', api_views.DashboardOverviewAPIView.as_view(), name='api-dashboard-overview'),
    path('', include(router.urls)),
]
