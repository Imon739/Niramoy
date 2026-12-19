"""Django Channels WebSocket consumers for real-time chat and notifications."""
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone
from config.feature_flags import FEATURE_FROZEN_MESSAGE, is_feature_frozen
from modules.accounts.activity_logger import log_activity


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.conversation_id = int(self.scope['url_route']['kwargs']['conversation_id'])
        self.room_group_name = f'chat_{self.conversation_id}'
        user = self.scope.get('user')
        if not user or not user.is_authenticated:
            await self.close(code=4001)
            return

        if is_feature_frozen('messaging'):
            await self.close(code=4003)
            return

        allowed = await self.is_participant(user.id, self.conversation_id)
        if not allowed:
            await self.close(code=4003)
            return

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        if is_feature_frozen('messaging'):
            await self.send(text_data=json.dumps({
                'type': 'error',
                'detail': FEATURE_FROZEN_MESSAGE,
            }))
            return
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            return
        content = (data.get('message') or '').strip()
        if not content:
            return
        user = self.scope['user']
        client = self.scope.get('client')
        headers = dict(self.scope.get('headers', []))
        saved = await self.save_message(
            user.id,
            self.conversation_id,
            content,
            client[0] if client else None,
            headers.get(b'user-agent', b'').decode('utf-8', errors='replace'),
        )
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'id': saved['id'],
                'message': content,
                'sender_id': user.id,
                'sender_name': saved['sender_name'],
                'time': saved['time'],
            }
        )
        if saved['recipient_id'] and saved['notif_id'] and not is_feature_frozen('realtime_notifications'):
            await self.channel_layer.group_send(
                f"user_notif_{saved['recipient_id']}",
                {
                    'type': 'push_notification',
                    'id': saved['notif_id'],
                    'title': f"New message from {saved['sender_name']}",
                    'message': content[:80],
                    'link': saved['notif_link'],
                }
            )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'chat_message',
            'id': event['id'],
            'message': event['message'],
            'sender_id': event['sender_id'],
            'sender_name': event['sender_name'],
            'time': event['time'],
        }))

    @database_sync_to_async
    def is_participant(self, user_id, conversation_id):
        from .models import Conversation
        return Conversation.objects.filter(id=conversation_id).filter(
            user_id=user_id
        ).exists() or Conversation.objects.filter(id=conversation_id, dietitian_id=user_id).exists()

    @database_sync_to_async
    def save_message(self, user_id, conversation_id, content, ip_address=None, user_agent=''):
        from django.contrib.auth.models import User
        from .models import Conversation, ChatMessage, Notification
        sender = User.objects.select_related('profile').get(id=user_id)
        conv = Conversation.objects.select_related('user', 'user__profile', 'dietitian', 'dietitian__profile').get(id=conversation_id)
        msg = ChatMessage.objects.create(conversation=conv, sender=sender, content=content)
        log_activity(
            user=sender,
            action='CONSULTATION_MESSAGE',
            description='Sent a consultation message.',
            related_table='chat_messages',
            related_record_id=msg.id,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        conv.last_message_at = timezone.now()
        conv.save(update_fields=['last_message_at'])

        sender_name = getattr(getattr(sender, 'profile', None), 'full_name', '') or sender.username
        recipient = conv.dietitian if sender.id == conv.user_id else conv.user
        notif_link = '/chat/' if getattr(getattr(recipient, 'profile', None), 'role', 'user') == 'user' else '/chat/messages/'
        notif_id = None
        if not is_feature_frozen('realtime_notifications'):
            notif = Notification.objects.create(
                user=recipient,
                title=f'New message from {sender_name}',
                message=content[:80],
                notification_type='message',
                link=notif_link,
            )
            notif_id = notif.id
        return {
            'id': msg.id,
            'sender_name': sender_name,
            'time': timezone.localtime(msg.created_at).strftime('%I:%M %p').lstrip('0'),
            'recipient_id': recipient.id,
            'notif_id': notif_id,
            'notif_link': notif_link,
        }


class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        user = self.scope.get('user')
        if not user or not user.is_authenticated:
            await self.close(code=4001)
            return
        if is_feature_frozen('realtime_notifications'):
            await self.close(code=4003)
            return
        self.group_name = f'user_notif_{user.id}'
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def push_notification(self, event):
        await self.send(text_data=json.dumps({
            'type': 'notification',
            'id': event['id'],
            'title': event['title'],
            'message': event['message'],
            'link': event.get('link', ''),
        }))
