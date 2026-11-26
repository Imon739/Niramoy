"""Communication models for NIRAMOY messaging and notifications."""
from django.db import models
from django.contrib.auth.models import User


class Notification(models.Model):
    """User notifications."""
    TYPE_CHOICES = [
        ('plan_assigned', 'Diet Plan Assigned'),
        ('message', 'New Message'),
        ('reminder', 'Reminder'),
        ('blog', 'New Blog Post'),
        ('system', 'System'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='system')
    is_read = models.BooleanField(default=False)
    link = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.title}"

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']


class Conversation(models.Model):
    """Chat conversation between user and dietitian."""
    user = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name='user_conversations'
    )
    dietitian = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name='dietitian_conversations'
    )
    subject = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)
    last_message_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} <-> {self.dietitian.username}"

    class Meta:
        db_table = 'conversations'
        ordering = ['-last_message_at']
        unique_together = ['user', 'dietitian']


class ChatMessage(models.Model):
    """Individual chat message."""
    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE,
        related_name='messages'
    )
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender.username}: {self.content[:50]}"

    class Meta:
        db_table = 'chat_messages'
        ordering = ['created_at']
