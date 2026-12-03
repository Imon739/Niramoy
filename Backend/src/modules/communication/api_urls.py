"""REST API URL routing for communication."""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import api_views

router = DefaultRouter()
router.register(r'notifications', api_views.NotificationViewSet, basename='api-notifications')
router.register(r'conversations', api_views.ConversationViewSet, basename='api-conversations')
router.register(r'chat', api_views.ChatMessageViewSet, basename='api-chat')

urlpatterns = [
    path('', include(router.urls)),
]
