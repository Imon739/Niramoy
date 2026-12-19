"""REST API URL routing for accounts."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import api_views

router = DefaultRouter()
router.register(r'users', api_views.UserManagementViewSet, basename='api-users')
router.register(r'dietitians', api_views.DietitianApprovalViewSet, basename='api-dietitians')

urlpatterns = [
    path('login/', api_views.LoginAPIView.as_view(), name='api-login'),
    path('register/', api_views.RegisterAPIView.as_view(), name='api-register'),
    path('logout/', api_views.LogoutAPIView.as_view(), name='api-logout'),
    path('me/', api_views.CurrentUserAPIView.as_view(), name='api-me'),
    path('health-profile/', api_views.HealthProfileAPIView.as_view(), name='api-health-profile'),
    path('activity-history/', api_views.ActivityHistoryAPIView.as_view(), name='api-activity-history'),
    path('admin/activity-history/', api_views.AdminActivityHistoryAPIView.as_view(), name='api-admin-activity-history'),
    path('', include(router.urls)),
]