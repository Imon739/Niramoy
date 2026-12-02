"""Communication views (UI shell only; messaging disabled on partial main branch)."""
from django.shortcuts import render
from modules.accounts.views import get_base_context, role_required


def _chat_page(request, active_page):
    ctx = get_base_context(request, active_page)
    ctx.update({
        'conversations': [],
        'available_partners': [],
        'active_conv': None,
        'active_other_name': 'Care Team',
        'active_other_initials': 'CT',
        'chat_messages': [],
    })
    return render(request, 'communication/chat.html', ctx)


@role_required('user')
def chat_view(request):
    return _chat_page(request, 'Chat')


@role_required('dietitian')
def messages_view(request):
    return _chat_page(request, 'Messages')
