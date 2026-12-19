"""Blog views for users and dietitians."""
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.utils.text import slugify
from config.feature_flags import FEATURE_FROZEN_MESSAGE, has_search_or_filter_params, is_feature_frozen
from modules.accounts.views import get_base_context, role_required
from utils.uploads import validate_image_upload
from .models import BlogPost


@login_required
def health_blog_view(request):
    ctx = get_base_context(request, 'Health Blog')
    posts = BlogPost.objects.filter(status='published').select_related('author', 'author__profile')
    category = request.GET.get('category', 'All').strip()
    q = request.GET.get('q', '').strip()
    if is_feature_frozen('advanced_search_filtering') and has_search_or_filter_params(request.GET, ('category',)):
        messages.error(request, FEATURE_FROZEN_MESSAGE)
        category = 'All'
        q = ''
    else:
        if category and category != 'All':
            posts = posts.filter(category=category)
        if q:
            posts = posts.filter(
                Q(title__icontains=q) | Q(excerpt__icontains=q) | Q(tags__icontains=q)
            )
    ctx['posts'] = posts
    ctx['selected_category'] = category or 'All'
    ctx['query'] = q
    ctx['categories'] = BlogPost._meta.get_field('category').choices
    return render(request, 'blog/health_blog.html', ctx)


@login_required
def blog_detail_view(request, slug):
    ctx = get_base_context(request, 'Health Blog')
    post = get_object_or_404(BlogPost, slug=slug, status='published')
    if not is_feature_frozen('blog_engagement'):
        BlogPost.objects.filter(id=post.id).update(views_count=post.views_count + 1)
    ctx['post'] = post
    ctx['paragraphs'] = [p.strip() for p in post.content.replace('\r\n', '\n').split('\n\n') if p.strip()]
    ctx['tags_list'] = [t.strip() for t in post.tags.split(',') if t.strip()]
    return render(request, 'blog/blog_detail.html', ctx)


@role_required('dietitian')
def blog_management_view(request):
    ctx = get_base_context(request, 'Blog Management')
    if request.method == 'POST':
        if is_feature_frozen('blog_writing'):
            messages.error(request, FEATURE_FROZEN_MESSAGE)
            return redirect('blog:blog_management')
        action = request.POST.get('action', 'draft')
        post_id = request.POST.get('post_id')
        if action == 'delete' and post_id:
            BlogPost.objects.filter(id=post_id, author=request.user).delete()
            messages.success(request, 'Blog post deleted.')
            return redirect('blog:blog_management')

        if action == 'toggle_status' and post_id:
            post = get_object_or_404(BlogPost, id=post_id, author=request.user)
            if post.status == 'published':
                post.status = 'draft'
            else:
                post.status = 'published'
                if not post.published_at:
                    post.published_at = timezone.now()
            post.save()
            messages.success(request, f'"{post.title}" moved to {post.get_status_display()}.')
            return redirect('blog:blog_management')

        title = request.POST.get('title', '').strip()
        category = request.POST.get('category', 'nutrition')
        excerpt = request.POST.get('excerpt', '').strip()
        content = request.POST.get('content', '').strip()
        tags = request.POST.get('tags', '').strip()
        status_val = 'published' if action == 'publish' else 'draft'
        cover = request.FILES.get('cover_image')

        if not title or not content:
            messages.error(request, 'Title and article content are required.')
            return redirect('blog:blog_management')

        if cover:
            try:
                validate_image_upload(cover)
            except ValidationError as exc:
                messages.error(request, exc.message)
                return redirect('blog:blog_management')

        if post_id:
            post = get_object_or_404(BlogPost, id=post_id, author=request.user)
            post.title = title
            post.category = category
            post.excerpt = excerpt
            post.content = content
            post.tags = tags
            post.status = status_val
            if status_val == 'published' and not post.published_at:
                post.published_at = timezone.now()
            if cover:
                post.cover_image = cover
            post.save()
            messages.success(request, f'Blog post "{post.title}" updated.')
        else:
            base_slug = slugify(title)[:200] or 'post'
            slug = base_slug
            counter = 1
            while BlogPost.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            post = BlogPost.objects.create(
                title=title,
                slug=slug,
                author=request.user,
                category=category,
                excerpt=excerpt,
                content=content,
                tags=tags,
                cover_image=cover,
                status=status_val,
                published_at=timezone.now() if status_val == 'published' else None,
            )
            messages.success(
                request,
                f'Blog post "{post.title}" {"published" if status_val == "published" else "saved as draft"}.'
            )
        return redirect('blog:blog_management')

    posts = BlogPost.objects.filter(author=request.user)
    q = request.GET.get('q', '').strip()
    cat = request.GET.get('category', 'All')
    st = request.GET.get('status', 'All')
    if is_feature_frozen('advanced_search_filtering') and has_search_or_filter_params(request.GET, ('category', 'status')):
        messages.error(request, FEATURE_FROZEN_MESSAGE)
        q = ''
        cat = 'All'
        st = 'All'
    else:
        if q:
            posts = posts.filter(Q(title__icontains=q) | Q(excerpt__icontains=q) | Q(tags__icontains=q))
        if cat != 'All':
            posts = posts.filter(category=cat)
        if st != 'All':
            posts = posts.filter(status=st.lower())

    all_own = BlogPost.objects.filter(author=request.user)
    ctx.update({
        'posts': posts,
        'total_count': all_own.count(),
        'published_count': all_own.filter(status='published').count(),
        'draft_count': all_own.filter(status='draft').count(),
        'query': q,
        'filter_category': cat,
        'filter_status': st,
    })
    return render(request, 'blog/blog_management.html', ctx)
