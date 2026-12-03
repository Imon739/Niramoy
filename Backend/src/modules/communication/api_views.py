"""REST API views for communication app."""
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import Notification, Conversation, ChatMessage
from .serializers import NotificationSerializer, ConversationSerializer, ChatMessageSerializer


class NotificationViewSet(viewsets.ModelViewSet):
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


class ConversationViewSet(viewsets.ModelViewSet):
    serializer_class = ConversationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Conversation.objects.filter(
            Q(user=self.request.user) | Q(dietitian=self.request.user)
        ).select_related('user', 'user__profile', 'dietitian', 'dietitian__profile')

    def create(self, request, *args, **kwargs):
        partner_id = request.data.get('partner_id')
        role = getattr(getattr(request.user, 'profile', None), 'role', 'user')
        if partner_id:
            partner = User.objects.filter(id=partner_id, is_active=True).select_related('profile').first()
            if not partner:
                return Response({'error': 'Partner not found.'}, status=status.HTTP_404_NOT_FOUND)
            if role == 'user':
                conv, _ = Conversation.objects.get_or_create(user=request.user, dietitian=partner)
            else:
                conv, _ = Conversation.objects.get_or_create(user=partner, dietitian=request.user)
            return Response(ConversationSerializer(conv).data, status=status.HTTP_201_CREATED)
        return super().create(request, *args, **kwargs)

    @action(detail=False, methods=['get'])
    def partners(self, request):
        role = getattr(getattr(request.user, 'profile', None), 'role', 'user')
        if role == 'user':
            qs = User.objects.filter(
                profile__role='dietitian', is_active=True, dietitian_profile__is_verified=True
            ).select_related('profile')
        else:
            qs = User.objects.filter(profile__role='user', is_active=True).select_related('profile')
        return Response({
            'results': [
                {
                    'id': u.id,
                    'full_name': getattr(getattr(u, 'profile', None), 'full_name', '') or u.username,
                    'email': u.email,
                }
                for u in qs
            ]
        })


class ChatMessageViewSet(viewsets.ModelViewSet):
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
