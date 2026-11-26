"""Django Channels WebSocket consumers for real-time chat and notifications."""
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.conversation_id = self.scope['url_route']['kwargs']['conversation_id']
        self.room_group_name = f'chat_{self.conversation_id}'
        user = self.scope.get('user')
        if not user or not user.is_authenticated:
            await self.close()
            return

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        content = data.get('message', '').strip()
        if not content:
            return
        user = self.scope['user']
        msg = await self.save_message(user, self.conversation_id, content)
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': content,
                'sender_id': user.id,
                'sender_name': getattr(getattr(user, 'profile', None), 'full_name', user.username),
                'time': msg['time'],
            }
        )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps(event))

    @database_sync_to_async
    def save_message(self, user, conversation_id, content):
        from .models import Conversation, ChatMessage
        conv = Conversation.objects.get(id=conversation_id)
        msg = ChatMessage.objects.create(conversation=conv, sender=user, content=content)
        conv.last_message_at = timezone.now()
        conv.save(update_fields=['last_message_at'])
        return {'id': msg.id, 'time': msg.created_at.strftime('%I:%M %p')}
