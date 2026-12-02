"""REST API views for blog app (read-only on partial main branch)."""
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from middleware.permissions import IsDietitianOrAdmin
from .models import BlogPost
from .serializers import BlogPostSerializer


class PublishedBlogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = BlogPostSerializer
    permission_classes = [IsAuthenticated]
    queryset = BlogPost.objects.filter(status='published').select_related('author', 'author__profile')
    search_fields = ['title', 'excerpt', 'content']
    filterset_fields = ['category']


class BlogManagementViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = BlogPostSerializer
    permission_classes = [IsAuthenticated, IsDietitianOrAdmin]
    search_fields = ['title', 'excerpt']
    filterset_fields = ['category', 'status']

    def get_queryset(self):
        return BlogPost.objects.filter(author=self.request.user)
