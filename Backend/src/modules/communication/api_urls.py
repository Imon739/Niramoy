"""REST API URL routing for communication (notifications only; chat disabled on main)."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import api_views

router = DefaultRouter()
router.register(r'notifications', api_views.NotificationViewSet, basename='api-notifications')

urlpatterns = [
    path('', include(router.urls)),
]
