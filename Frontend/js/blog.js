/**
 * Health Blog, Blog Detail, and Dietitian Blog Management controllers.
 */
async function initHealthBlogPage() {
  const session = await bootstrapProtectedPage('Health Blog');
  if (!session) return;

  const form = document.getElementById('blog-filter-form');
  const qInput = document.getElementById('blog-search-input');
  const catSelect = document.getElementById('blog-category-select');
  const grid = document.getElementById('blog-grid');

  async function loadPosts() {
    const params = new URLSearchParams();
    const q = qInput?.value.trim() || '';
    const cat = catSelect?.value || 'All';
    if (q) params.set('search', q);
    if (cat && cat !== 'All') params.set('category', cat);

    try {
      const res = await apiFetch(`/api/blog/published/${params.toString() ? '?' + params.toString() : ''}`);
      const posts = res.results || res || [];
      if (!grid) return;

      if (!posts.length) {
        grid.innerHTML = '<div class="card empty-state" style="grid-column:1/-1">No published articles match your filter.</div>';
        return;
      }

      grid.innerHTML = posts.map((post) => {
        const imgUrl = resolveMediaUrl(post.cover_image, 'images/health-blog-cover.jpg');
        const dateStr = formatShortDate(post.published_at || post.created_at);
        const excerpt = (post.excerpt || '').split(/\s+/).slice(0, 22).join(' ');
        return `
          <section class="card blog-card">
            <img src="${escapeHtml(imgUrl)}" alt="${escapeHtml(post.title)}">
            <div>
              <span class="pill">${escapeHtml(post.category_display || post.category)}</span>
              <h2>${escapeHtml(post.title)}</h2>
              <p>${escapeHtml(excerpt)}</p>
              <small>${escapeHtml(post.author_name || 'NIRAMOY Dietitian')} · ${escapeHtml(dateStr)}</small>
              <a href="${APP_ROUTES.blogDetail}?id=${encodeURIComponent(post.id)}" class="btn btn-soft">
                Read article ${renderIcon('arrow', 16)}
              </a>
            </div>
          </section>
        `;
      }).join('');
    } catch (e) {
      console.error(e);
    }
  }

  form?.addEventListener('submit', (e) => {
    e.preventDefault();
    loadPosts();
  });
  catSelect?.addEventListener('change', loadPosts);
  loadPosts();
}

async function initBlogDetailPage() {
  const session = await bootstrapProtectedPage('Health Blog');
  if (!session) return;

  const container = document.getElementById('blog-detail-article');
  if (!container) return;

  const params = new URLSearchParams(window.location.search);
  const id = params.get('id');
  const slug = params.get('slug');

  try {
    let post = null;
    if (id) {
      post = await apiFetch(`/api/blog/published/${encodeURIComponent(id)}/`);
    } else if (slug) {
      const res = await apiFetch('/api/blog/published/');
      const list = res.results || res || [];
      post = list.find((p) => p.slug === slug) || null;
    }

    if (!post) {
      container.innerHTML = `<a href="${APP_ROUTES.healthBlog}" class="article-back" style="display:inline-block">← Back to Health Blog</a><div class="empty-state">Article not found.</div>`;
      return;
    }

    document.title = `${post.title} – Niramoy`;
    const imgUrl = resolveMediaUrl(post.cover_image, 'images/health-blog-cover.jpg');
    const dateStr = formatShortDate(post.published_at || post.created_at);
    const paragraphs = String(post.content || '')
      .replace(/\r\n/g, '\n')
      .split('\n\n')
      .map((p) => p.trim())
      .filter(Boolean);

    container.innerHTML = `
      <a href="${APP_ROUTES.healthBlog}" class="article-back" style="display:inline-block">← Back to Health Blog</a>
      <img src="${escapeHtml(imgUrl)}" alt="${escapeHtml(post.title)}">
      <div>
        <span class="pill">${escapeHtml(post.category_display || post.category)}</span>
        <h1>${escapeHtml(post.title)}</h1>
        <p class="article-meta">
          <span class="avatar avatar-sm">${escapeHtml(initialsOf(post.author_name || 'DR'))}</span>
          ${escapeHtml(post.author_name || 'NIRAMOY Dietitian')} · ${escapeHtml(dateStr)}
        </p>
        ${paragraphs.map((p) => `<p>${escapeHtml(p)}</p>`).join('')}
      </div>
    `;
  } catch (e) {
    container.innerHTML = `<a href="${APP_ROUTES.healthBlog}" class="article-back" style="display:inline-block">← Back to Health Blog</a><div class="empty-state">Unable to load article.</div>`;
  }
}

async function initBlogManagementPage() {
  const session = await bootstrapProtectedPage('Blog Management', ['dietitian', 'admin']);
  if (!session) return;

  let postsCache = [];
  const searchInput = document.getElementById('bm-search');
  const catFilter = document.getElementById('bm-category-filter');
  const statusFilter = document.getElementById('bm-status-filter');
  const listEl = document.getElementById('bm-article-list');

  function renderPosts() {
    const q = (searchInput?.value || '').toLowerCase();
    const cat = catFilter?.value || 'All';
    const st = statusFilter?.value || 'All';

    const filtered = postsCache.filter((p) => {
      if (cat !== 'All' && p.category !== cat) return false;
      if (st !== 'All' && p.status !== st) return false;
      if (q && !`${p.title} ${p.excerpt} ${p.tags}`.toLowerCase().includes(q)) return false;
      return true;
    });

    if (!listEl) return;
    if (!filtered.length) {
      listEl.innerHTML = '<div class="empty-state">No blog posts match your filters. Click "Create blog post" to write your first article.</div>';
      return;
    }

    listEl.innerHTML = filtered.map((post) => {
      const imgUrl = resolveMediaUrl(post.cover_image, 'images/health-blog-cover.jpg');
      const dateStr = formatShortDate(post.created_at);
      return `
        <div>
          <img src="${escapeHtml(imgUrl)}" alt="${escapeHtml(post.title)}">
          <p>
            <b>${escapeHtml(post.title)}</b>
            <small>${escapeHtml(post.category_display || post.category)} · ${escapeHtml(dateStr)}${post.tags ? ' · ' + escapeHtml(post.tags) : ''}</small>
          </p>
          <button type="button" data-toggle-blog="${post.id}" class="pill ${post.status !== 'published' ? 'pill-gray' : ''}" style="border:0;cursor:pointer;" title="Click to toggle Published/Draft">
            ${escapeHtml(post.status === 'published' ? 'Published' : 'Draft')}
          </button>
          ${post.status === 'published' ? `<a href="${APP_ROUTES.blogDetail}?id=${encodeURIComponent(post.id)}" class="btn btn-soft">View</a>` : ''}
          <button type="button" class="btn btn-ghost" data-edit-blog="${post.id}">
            ${renderIcon('edit', 15)} Edit
          </button>
          <button type="button" class="delete-icon" data-delete-blog="${post.id}" title="Delete post">
            ${renderIcon('trash', 16)}
          </button>
        </div>
      `;
    }).join('');

    listEl.querySelectorAll('[data-toggle-blog]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        try {
          await apiFetch(`/api/blog/manage/${btn.getAttribute('data-toggle-blog')}/toggle_status/`, { method: 'POST' });
          loadManagedPosts();
        } catch (err) {
          showToast(err.message || 'Blog status update unavailable.');
        }
      });
    });

    listEl.querySelectorAll('[data-edit-blog]').forEach((btn) => {
      btn.addEventListener('click', () => openEditBlogModal(Number(btn.getAttribute('data-edit-blog'))));
    });

    listEl.querySelectorAll('[data-delete-blog]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        try {
          await apiFetch(`/api/blog/manage/${btn.getAttribute('data-delete-blog')}/`, { method: 'DELETE' });
          showToast('Blog post deleted.');
          loadManagedPosts();
        } catch (err) {
          showToast(err.message || 'Could not delete blog post.');
        }
      });
    });
  }

  async function loadManagedPosts() {
    try {
      const res = await apiFetch('/api/blog/manage/');
      postsCache = res.results || res || [];
      const total = postsCache.length;
      const published = postsCache.filter((p) => p.status === 'published').length;
      const drafts = total - published;
      document.getElementById('bm-total-count').textContent = total;
      document.getElementById('bm-published-count').textContent = published;
      document.getElementById('bm-draft-count').textContent = drafts;
      document.getElementById('bm-visible-count').textContent = published;
      renderPosts();
    } catch (e) {
      console.error(e);
    }
  }

  function openCreateBlogModal() {
    document.getElementById('blog-modal-title').textContent = 'Create blog post';
    document.getElementById('blog-id-input').value = '';
    document.getElementById('blog-title-input').value = '';
    document.getElementById('blog-tags-input').value = '';
    document.getElementById('blog-excerpt-input').value = '';
    document.getElementById('blog-content-input').value = '';
    document.getElementById('blog-cover-input').value = '';
    document.getElementById('blog-modal').style.display = 'grid';
  }

  function openEditBlogModal(id) {
    const p = postsCache.find((item) => item.id === id);
    if (!p) return;
    document.getElementById('blog-modal-title').textContent = 'Edit blog post';
    document.getElementById('blog-id-input').value = p.id;
    document.getElementById('blog-title-input').value = p.title || '';
    document.getElementById('blog-category-input').value = p.category || 'nutrition';
    document.getElementById('blog-tags-input').value = p.tags || '';
    document.getElementById('blog-excerpt-input').value = p.excerpt || '';
    document.getElementById('blog-content-input').value = p.content || '';
    document.getElementById('blog-cover-input').value = '';
    document.getElementById('blog-modal').style.display = 'grid';
  }

  document.getElementById('open-blog-modal-btn')?.addEventListener('click', openCreateBlogModal);
  searchInput?.addEventListener('input', renderPosts);
  catFilter?.addEventListener('change', renderPosts);
  statusFilter?.addEventListener('change', renderPosts);

  let blogAction = 'publish';
  document.querySelectorAll('#blog-form button[data-blog-action]').forEach((btn) => {
    btn.addEventListener('click', () => { blogAction = btn.getAttribute('data-blog-action'); });
  });

  document.getElementById('blog-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('blog-id-input').value.trim();
    const statusVal = blogAction === 'draft' ? 'draft' : 'published';
    const fileInput = document.getElementById('blog-cover-input');
    const hasFile = fileInput && fileInput.files && fileInput.files.length > 0;

    let body;
    if (hasFile) {
      const fd = new FormData();
      fd.append('title', document.getElementById('blog-title-input').value.trim());
      fd.append('category', document.getElementById('blog-category-input').value);
      fd.append('tags', document.getElementById('blog-tags-input').value.trim());
      fd.append('excerpt', document.getElementById('blog-excerpt-input').value.trim());
      fd.append('content', document.getElementById('blog-content-input').value.trim());
      fd.append('status', statusVal);
      fd.append('cover_image', fileInput.files[0]);
      body = fd;
    } else {
      body = JSON.stringify({
        title: document.getElementById('blog-title-input').value.trim(),
        category: document.getElementById('blog-category-input').value,
        tags: document.getElementById('blog-tags-input').value.trim(),
        excerpt: document.getElementById('blog-excerpt-input').value.trim(),
        content: document.getElementById('blog-content-input').value.trim(),
        status: statusVal,
      });
    }

    try {
      if (id) {
        await apiFetch(`/api/blog/manage/${id}/`, { method: 'PATCH', body });
        showToast('Article updated.');
      } else {
        await apiFetch('/api/blog/manage/', { method: 'POST', body });
        showToast(statusVal === 'published' ? 'Article published!' : 'Article saved as draft.');
      }
      document.getElementById('blog-modal').style.display = 'none';
      loadManagedPosts();
    } catch (err) {
      showToast(err.message || 'Could not save blog post.');
    }
  });

  loadManagedPosts();
}
