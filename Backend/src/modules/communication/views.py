"""Chat and messaging views for users and dietitians."""
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils import timezone
from config.feature_flags import FEATURE_FROZEN_MESSAGE, is_feature_frozen
from modules.accounts.views import get_base_context, role_required
from modules.accounts.activity_logger import log_activity
from .models import Conversation, ChatMessage, Notification


def _chat_page(request, active_page):
    ctx = get_base_context(request, active_page)
    user = request.user
    role = ctx['user_role']
    messaging_frozen = is_feature_frozen('messaging')

    if messaging_frozen:
        ctx.update({
            'conversations': [],
            'available_partners': User.objects.none(),
            'active_conv': None,
            'active_other_name': 'Care Team',
            'active_other_initials': 'CT',
            'chat_messages': [],
        })
        return render(request, 'communication/chat.html', ctx)

    # Start or open conversation with a chosen partner (?with=<id>)
    partner_id = request.GET.get('with')
    if partner_id and partner_id.isdigit():
        if messaging_frozen:
            messages.error(request, FEATURE_FROZEN_MESSAGE)
            return redirect(request.path)
        partner = User.objects.filter(id=int(partner_id), is_active=True).first()
        if partner:
            if role == 'dietitian':
                conv, _ = Conversation.objects.get_or_create(user=partner, dietitian=user)
            else:
                conv, _ = Conversation.objects.get_or_create(user=user, dietitian=partner)
            return redirect(f"{request.path}?conv={conv.id}")

    if role == 'dietitian':
        conversations = Conversation.objects.filter(dietitian=user).select_related('user', 'user__profile')
        available_partners = User.objects.filter(profile__role='user', is_active=True).select_related('profile')
        if not messaging_frozen and not conversations.exists():
            first_user = available_partners.first()
            if first_user:
                Conversation.objects.get_or_create(user=first_user, dietitian=user)
                conversations = Conversation.objects.filter(dietitian=user).select_related('user', 'user__profile')
    else:
        conversations = Conversation.objects.filter(user=user).select_related('dietitian', 'dietitian__profile')
        available_partners = User.objects.filter(
            profile__role='dietitian', dietitian_profile__is_verified=True, is_active=True
        ).select_related('profile')
        if not messaging_frozen and not conversations.exists():
            first_dietitian = available_partners.first()
            if first_dietitian:
                Conversation.objects.get_or_create(user=user, dietitian=first_dietitian)
                conversations = Conversation.objects.filter(user=user).select_related('dietitian', 'dietitian__profile')

    conv_id = request.GET.get('conv')
    active_conv = conversations.filter(id=conv_id).first() if conv_id else None
    if not active_conv:
        active_conv = conversations.first()

    if request.method == 'POST':
        if messaging_frozen:
            messages.error(request, FEATURE_FROZEN_MESSAGE)
            return redirect(f"{request.path}?conv={active_conv.id}" if active_conv else request.path)
        if active_conv:
            content = request.POST.get('content', '').strip()
            if content:
                message = ChatMessage.objects.create(conversation=active_conv, sender=user, content=content)
                active_conv.last_message_at = timezone.now()
                active_conv.save(update_fields=['last_message_at'])
                log_activity(
                    user=user,
                    action='CONSULTATION_MESSAGE',
                    description='Sent a consultation message.',
                    related_table='chat_messages',
                    related_record_id=message.id,
                    request=request,
                )
                recipient = active_conv.dietitian if user == active_conv.user else active_conv.user
                if not is_feature_frozen('realtime_notifications'):
                    Notification.objects.create(
                        user=recipient,
                        title=f"New message from {ctx['user_display_name']}",
                        message=content[:80],
                        notification_type='message',
                        link='/chat/' if getattr(getattr(recipient, 'profile', None), 'role', 'user') == 'user' else '/chat/messages/',
                    )
            return redirect(f"{request.path}?conv={active_conv.id}")

    messages_list = []
    if active_conv:
        if not messaging_frozen:
            active_conv.messages.filter(~Q(sender=user), is_read=False).update(is_read=True)
        for m in active_conv.messages.select_related('sender', 'sender__profile'):
            messages_list.append({
                'mine': m.sender_id == user.id,
                'text': m.content,
                'time': timezone.localtime(m.created_at).strftime('%I:%M %p').lstrip('0'),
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
            'time': timezone.localtime(last_msg.created_at).strftime('%I:%M') if last_msg else '',
            'active': active_conv and c.id == active_conv.id,
        })

    active_other_name = ''
    if active_conv:
        other = active_conv.user if role == 'dietitian' else active_conv.dietitian
        active_other_name = getattr(getattr(other, 'profile', None), 'full_name', '') or other.username

    ctx.update({
        'conversations': conv_items,
        'available_partners': available_partners,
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
