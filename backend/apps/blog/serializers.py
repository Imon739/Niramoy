"""Serializers for blog app."""
from rest_framework import serializers
from .models import BlogPost


class BlogPostSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='author.profile.full_name', read_only=True)
    category_display = serializers.CharField(source='get_category_display', read_only=True)

    class Meta:
        model = BlogPost
        fields = [
            'id', 'title', 'slug', 'author', 'author_name', 'content',
            'excerpt', 'cover_image', 'category', 'category_display',
            'tags', 'status', 'views_count', 'published_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'slug', 'author', 'views_count', 'published_at', 'created_at', 'updated_at']
