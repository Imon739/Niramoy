"""REST API views for communication app."""
from django.db.models import Q
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from config.feature_flags import FeatureFreezeMixin
from modules.accounts.activity_logger import log_activity
from .models import Notification, Conversation, ChatMessage
from .serializers import NotificationSerializer, ConversationSerializer, ChatMessageSerializer


class NotificationViewSet(FeatureFreezeMixin, viewsets.ModelViewSet):
    frozen_feature = 'realtime_notifications'
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        notif = self.get_object()
        notif.is_read = True
        notif.save()
        return Response({'status': 'read'})

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({'status': 'all read'})


class ConversationViewSet(FeatureFreezeMixin, viewsets.ModelViewSet):
    frozen_feature = 'messaging'
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Conversation.objects.filter(
            Q(user=self.request.user) | Q(dietitian=self.request.user)
        )


class ChatMessageViewSet(FeatureFreezeMixin, viewsets.ModelViewSet):
    frozen_feature = 'messaging'
    serializer_class = ChatMessageSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['conversation']

    def get_queryset(self):
        return ChatMessage.objects.filter(
            Q(conversation__user=self.request.user) | Q(conversation__dietitian=self.request.user)
        )

    def perform_create(self, serializer):
        msg = serializer.save(sender=self.request.user)
        msg.conversation.last_message_at = timezone.now()
        msg.conversation.save(update_fields=['last_message_at'])
        log_activity(
            user=self.request.user,
            action='CONSULTATION_MESSAGE',
            description='Sent a consultation message.',
            related_table='chat_messages',
            related_record_id=msg.id,
            request=self.request,
        )
