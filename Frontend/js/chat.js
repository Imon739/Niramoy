/**
 * Real-Time WebSocket Chat & Messaging controller (User Chat & Dietitian Messages).
 */
async function initChatPage() {
  const session = await fetchCurrentSession();
  if (!session) {
    window.location.href = APP_ROUTES.login;
    return;
  }
  const role = session.profile?.role || 'user';
  if (!['user', 'dietitian'].includes(role)) {
    window.location.href = getHomeForSession(session);
    return;
  }
  const activeNav = role === 'dietitian' ? 'Messages' : 'Chat';
  const authed = await bootstrapProtectedPage(activeNav, ['user', 'dietitian']);
  if (!authed) return;

  const currentUserId = Number(authed.user?.id);
  const partnerSelect = document.getElementById('new-conv-partner');
  const convListEl = document.getElementById('chat-conv-list');
  const convSearchEl = document.getElementById('conv-search');
  const messagesBox = document.getElementById('chat-messages');
  const headerAvatar = document.getElementById('chat-active-avatar');
  const headerName = document.getElementById('chat-active-name');
  const statusEl = document.getElementById('ws-status');
  const form = document.getElementById('chat-form');
  const input = document.getElementById('chat-input');

  let conversations = [];
  let activeConvId = null;
  let socket = null;
  let wsConnected = false;

  function formatBubbleTime(iso) {
    if (!iso) return 'Just now';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso);
    return d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
  }

  function appendBubble(text, time, mine) {
    document.getElementById('chat-empty')?.remove();
    const div = document.createElement('div');
    div.className = 'bubble' + (mine ? ' mine' : '');
    const p = document.createElement('p');
    p.textContent = text;
    const span = document.createElement('span');
    span.textContent = time;
    div.appendChild(p);
    div.appendChild(span);
    messagesBox.appendChild(div);
    messagesBox.scrollTop = messagesBox.scrollHeight;

    const activePreview = document.querySelector(`.conversation[data-conv-id="${activeConvId}"] small`);
    if (activePreview) activePreview.textContent = text.slice(0, 35);
  }

  function connectWS(convId) {
    if (socket) {
      try { socket.close(); } catch (e) {}
      socket = null;
      wsConnected = false;
    }
    if (!convId) return;
    if (statusEl) statusEl.innerHTML = '<i></i> Connecting live...';

    try {
      socket = new WebSocket(`${WS_BASE_URL}/ws/chat/${convId}/`);
      socket.onopen = () => {
        wsConnected = true;
        if (statusEl) statusEl.innerHTML = '<i></i> Connected (Real-Time)';
      };
      socket.onmessage = (event) => {
        const data = JSON.parse(event.data || '{}');
        if (data.type === 'chat_message') {
          appendBubble(data.message, data.time, Number(data.sender_id) === currentUserId);
        }
      };
      socket.onclose = () => {
        wsConnected = false;
        if (statusEl) statusEl.innerHTML = '<i></i> Standard sync mode';
      };
      socket.onerror = () => {
        wsConnected = false;
      };
    } catch (e) {
      wsConnected = false;
      if (statusEl) statusEl.innerHTML = '<i></i> Standard sync mode';
    }
  }

  async function selectConversation(conv) {
    activeConvId = conv.id;
    const otherName = role === 'user' ? (conv.dietitian_name || 'Dietitian') : (conv.user_name || 'User');
    if (headerAvatar) headerAvatar.textContent = initialsOf(otherName);
    if (headerName) headerName.textContent = otherName;
    if (form) form.style.display = 'flex';

    document.querySelectorAll('#chat-conv-list .conversation').forEach((el) => {
      el.classList.toggle('active', Number(el.getAttribute('data-conv-id')) === conv.id);
    });

    try {
      const msgRes = await apiFetch(`/api/chat/?conversation=${conv.id}`);
      const msgs = (msgRes.results || msgRes || []).slice();
      messagesBox.innerHTML = '<div class="day-label">CONVERSATION</div>';
      if (!msgs.length) {
        messagesBox.innerHTML += '<div class="empty-state" id="chat-empty">Start the conversation by sending a message below.</div>';
      } else {
        msgs.forEach((m) => {
          appendBubble(m.content, formatBubbleTime(m.created_at), Number(m.sender) === currentUserId);
        });
      }
      messagesBox.scrollTop = messagesBox.scrollHeight;
    } catch (e) {
      console.error(e);
    }

    connectWS(conv.id);
  }

  function renderConversations() {
    if (!convListEl) return;
    if (!conversations.length) {
      convListEl.innerHTML = '<div class="empty-state">No conversations yet.</div>';
      if (form) form.style.display = 'none';
      return;
    }

    convListEl.innerHTML = conversations.map((c) => {
      const otherName = role === 'user' ? (c.dietitian_name || 'Dietitian') : (c.user_name || 'User');
      const isActive = c.id === activeConvId;
      return `
        <a href="#conv-${c.id}" class="conversation ${isActive ? 'active' : ''}" data-conv-id="${c.id}">
          <span class="avatar">${escapeHtml(initialsOf(otherName))}</span>
          <p><b>${escapeHtml(otherName)}</b><small>${escapeHtml(c.last_message || 'Start chatting')}</small></p>
          <span><i></i>${escapeHtml(c.last_message_at ? formatShortDate(c.last_message_at) : '')}</span>
        </a>
      `;
    }).join('');

    convListEl.querySelectorAll('.conversation[data-conv-id]').forEach((el) => {
      el.addEventListener('click', (e) => {
        e.preventDefault();
        const id = Number(el.getAttribute('data-conv-id'));
        const found = conversations.find((c) => c.id === id);
        if (found) selectConversation(found);
      });
    });
  }

  async function loadPartnersAndConvs(selectId = null) {
    try {
      const [partnersRes, convRes] = await Promise.all([
        apiFetch('/api/conversations/partners/').catch(() => ({ results: [] })),
        apiFetch('/api/conversations/'),
      ]);
      const partners = partnersRes.results || partnersRes || [];
      if (partnerSelect) {
        if (partners.length) {
          partnerSelect.innerHTML = `<option value="">+ New conversation...</option>` +
            partners.map((p) => `<option value="${p.id}">${escapeHtml(p.full_name || p.email)}</option>`).join('');
        } else {
          partnerSelect.style.display = 'none';
        }
      }

      conversations = convRes.results || convRes || [];
      const target = (selectId && conversations.find((c) => c.id === selectId)) || conversations[0] || null;
      activeConvId = target ? target.id : null;
      renderConversations();
      if (target) await selectConversation(target);
    } catch (err) {
      if (convListEl) convListEl.innerHTML = '<div class="empty-state">Messaging unavailable right now.</div>';
      if (statusEl) statusEl.innerHTML = '<i></i> Messaging unavailable';
    }
  }

  partnerSelect?.addEventListener('change', async () => {
    const partnerId = partnerSelect.value;
    if (!partnerId) return;
    try {
      const conv = await apiFetch('/api/conversations/', {
        method: 'POST',
        body: JSON.stringify({ partner_id: Number(partnerId) }),
      });
      partnerSelect.value = '';
      await loadPartnersAndConvs(conv.id);
    } catch (err) {
      showToast(err.message || 'Could not start conversation.');
    }
  });

  convSearchEl?.addEventListener('input', (e) => {
    const q = e.target.value.toLowerCase();
    document.querySelectorAll('#chat-conv-list .conversation').forEach((item) => {
      item.style.display = item.textContent.toLowerCase().includes(q) ? 'flex' : 'none';
    });
  });

  form?.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!activeConvId) return;
    const text = input.value.trim();
    if (!text) return;

    if (wsConnected && socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify({ message: text }));
      input.value = '';
    } else {
      try {
        const msg = await apiFetch('/api/chat/', {
          method: 'POST',
          body: JSON.stringify({ conversation: activeConvId, content: text }),
        });
        appendBubble(msg.content || text, formatBubbleTime(msg.created_at), true);
        input.value = '';
      } catch (err) {
        showToast(err.message || 'Could not send message.');
      }
    }
  });

  loadPartnersAndConvs();
}
