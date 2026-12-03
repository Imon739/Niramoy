"""REST API views for blog app."""
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.utils import timezone
from django.utils.text import slugify
from middleware.permissions import IsDietitianOrAdmin
from .models import BlogPost
from .serializers import BlogPostSerializer


class PublishedBlogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = BlogPostSerializer
    permission_classes = [IsAuthenticated]
    queryset = BlogPost.objects.filter(status='published').select_related('author', 'author__profile')
    search_fields = ['title', 'excerpt', 'content', 'tags']
    filterset_fields = ['category']


class BlogManagementViewSet(viewsets.ModelViewSet):
    serializer_class = BlogPostSerializer
    permission_classes = [IsAuthenticated, IsDietitianOrAdmin]
    search_fields = ['title', 'excerpt', 'tags']
    filterset_fields = ['category', 'status']

    def get_queryset(self):
        return BlogPost.objects.filter(author=self.request.user).select_related('author', 'author__profile')

    def perform_create(self, serializer):
        title = serializer.validated_data.get('title', 'post')
        base_slug = slugify(title) or 'post'
        slug = base_slug
        counter = 1
        while BlogPost.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1
        st = serializer.validated_data.get('status', 'draft')
        serializer.save(
            author=self.request.user,
            slug=slug,
            published_at=timezone.now() if st == 'published' else None,
        )

    def perform_update(self, serializer):
        st = serializer.validated_data.get('status', serializer.instance.status)
        extra = {}
        if st == 'published' and not serializer.instance.published_at:
            extra['published_at'] = timezone.now()
        serializer.save(**extra)

    @action(detail=True, methods=['post'])
    def toggle_status(self, request, pk=None):
        post = self.get_object()
        post.status = 'draft' if post.status == 'published' else 'published'
        if post.status == 'published' and not post.published_at:
            post.published_at = timezone.now()
        post.save()
        return Response(BlogPostSerializer(post).data)
