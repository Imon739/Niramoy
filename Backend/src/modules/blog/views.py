"""Blog views (read-only on main; blog writing disabled)."""
from django.db.models import Q
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from modules.accounts.views import get_base_context, role_required
from .models import BlogPost


@login_required
def health_blog_view(request):
    ctx = get_base_context(request, 'Health Blog')
    posts = BlogPost.objects.filter(status='published').select_related('author', 'author__profile')
    category = request.GET.get('category', 'All').strip()
    q = request.GET.get('q', '').strip()
    if category and category != 'All':
        posts = posts.filter(category=category)
    if q:
        posts = posts.filter(Q(title__icontains=q) | Q(excerpt__icontains=q) | Q(tags__icontains=q))
    ctx['posts'] = posts
    ctx['selected_category'] = category or 'All'
    ctx['query'] = q
    ctx['categories'] = BlogPost._meta.get_field('category').choices
    return render(request, 'blog/health_blog.html', ctx)


@login_required
def blog_detail_view(request, slug):
    ctx = get_base_context(request, 'Health Blog')
    post = get_object_or_404(BlogPost, slug=slug, status='published')
    ctx['post'] = post
    ctx['paragraphs'] = [p.strip() for p in post.content.replace('\r\n', '\n').split('\n\n') if p.strip()]
    ctx['tags_list'] = [t.strip() for t in post.tags.split(',') if t.strip()]
    return render(request, 'blog/blog_detail.html', ctx)


@role_required('dietitian')
def blog_management_view(request):
    ctx = get_base_context(request, 'Blog Management')
    posts = BlogPost.objects.filter(author=request.user)
    ctx.update({
        'posts': posts,
        'total_count': posts.count(),
        'published_count': posts.filter(status='published').count(),
        'draft_count': posts.filter(status='draft').count(),
        'query': '',
        'filter_category': 'All',
        'filter_status': 'All',
    })
    return render(request, 'blog/blog_management.html', ctx)
