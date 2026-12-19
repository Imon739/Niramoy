"""REST API views for blog app."""
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from django.utils.text import slugify
from config.feature_flags import FeatureFreezeMixin
from middleware.permissions import IsDietitianOrAdmin
from .models import BlogPost
from .serializers import BlogPostSerializer


class PublishedBlogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = BlogPostSerializer
    permission_classes = [IsAuthenticated]
    queryset = BlogPost.objects.filter(status='published').select_related('author', 'author__profile')
    search_fields = ['title', 'excerpt', 'content']
    filterset_fields = ['category']


class BlogManagementViewSet(FeatureFreezeMixin, viewsets.ModelViewSet):
    frozen_feature = 'blog_writing'
    frozen_actions = ('create', 'update', 'partial_update', 'destroy')
    serializer_class = BlogPostSerializer
    permission_classes = [IsAuthenticated, IsDietitianOrAdmin]
    search_fields = ['title', 'excerpt']
    filterset_fields = ['category', 'status']

    def get_queryset(self):
        return BlogPost.objects.filter(author=self.request.user)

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
