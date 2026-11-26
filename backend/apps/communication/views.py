"""Chat and messaging views for users and dietitians."""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils import timezone
from apps.accounts.views import get_base_context, role_required
from .models import Conversation, ChatMessage, Notification


def _chat_page(request, active_page):
    ctx = get_base_context(request, active_page)
    user = request.user
    role = ctx['user_role']

    if role == 'dietitian':
        conversations = Conversation.objects.filter(dietitian=user).select_related('user', 'user__profile')
        # Ensure at least one conversation exists if there are users
        if not conversations.exists():
            first_user = User.objects.filter(profile__role='user').first()
            if first_user:
                Conversation.objects.get_or_create(user=first_user, dietitian=user)
                conversations = Conversation.objects.filter(dietitian=user).select_related('user', 'user__profile')
    else:
        conversations = Conversation.objects.filter(user=user).select_related('dietitian', 'dietitian__profile')
        if not conversations.exists():
            first_dietitian = User.objects.filter(profile__role='dietitian', is_active=True).first()
            if first_dietitian:
                Conversation.objects.get_or_create(user=user, dietitian=first_dietitian)
                conversations = Conversation.objects.filter(user=user).select_related('dietitian', 'dietitian__profile')

    conv_id = request.GET.get('conv')
    active_conv = None
    if conv_id:
        active_conv = conversations.filter(id=conv_id).first()
    if not active_conv:
        active_conv = conversations.first()

    if request.method == 'POST' and active_conv:
        content = request.POST.get('content', '').strip()
        if content:
            ChatMessage.objects.create(conversation=active_conv, sender=user, content=content)
            active_conv.last_message_at = timezone.now()
            active_conv.save(update_fields=['last_message_at'])
            recipient = active_conv.dietitian if user == active_conv.user else active_conv.user
            Notification.objects.create(
                user=recipient,
                title=f"New message from {ctx['user_display_name']}",
                message=content[:80],
                notification_type='message',
                link='/chat/' if recipient.profile.role == 'user' else '/chat/messages/',
            )
        return redirect(f"{request.path}?conv={active_conv.id}")

    messages_list = []
    if active_conv:
        active_conv.messages.filter(~Q(sender=user), is_read=False).update(is_read=True)
        for m in active_conv.messages.select_related('sender', 'sender__profile'):
            messages_list.append({
                'mine': m.sender_id == user.id,
                'text': m.content,
                'time': m.created_at.strftime('%I:%M %p').lstrip('0'),
            })

    conv_items = []
    for c in conversations:
        other = c.user if role == 'dietitian' else c.dietitian
        other_name = getattr(getattr(other, 'profile', None), 'full_name', '') or other.username
        last_msg = c.messages.last()
        conv_items.append({
            'id': c.id,
            'name': other_name,
            'initials': ''.join(p[0].upper() for p in other_name.replace('Dr. ', '').split()[:2]) or 'U',
            'preview': last_msg.content[:35] if last_msg else 'No messages yet',
            'time': last_msg.created_at.strftime('%I:%M') if last_msg else '',
            'active': active_conv and c.id == active_conv.id,
        })

    active_other_name = ''
    if active_conv:
        other = active_conv.user if role == 'dietitian' else active_conv.dietitian
        active_other_name = getattr(getattr(other, 'profile', None), 'full_name', '') or other.username

    ctx.update({
        'conversations': conv_items,
        'active_conv': active_conv,
        'active_other_name': active_other_name or 'Care Team',
        'active_other_initials': ''.join(p[0].upper() for p in active_other_name.replace('Dr. ', '').split()[:2]) or 'CT',
        'chat_messages': messages_list,
    })
    return render(request, 'communication/chat.html', ctx)


@role_required('user')
def chat_view(request):
    return _chat_page(request, 'Chat')


@role_required('dietitian')
def messages_view(request):
    return _chat_page(request, 'Messages')
