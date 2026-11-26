"""Blog models for NIRAMOY health blog."""
from django.db import models
from django.contrib.auth.models import User


class BlogPost(models.Model):
    """Health blog post by dietitians."""
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('published', 'Published'),
    ]

    title = models.CharField(max_length=300)
    slug = models.SlugField(max_length=300, unique=True)
    author = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name='blog_posts',
        limit_choices_to={'profile__role': 'dietitian'}
    )
    content = models.TextField()
    excerpt = models.TextField(blank=True, max_length=500)
    cover_image = models.ImageField(upload_to='blog_covers/', null=True, blank=True)
    category = models.CharField(max_length=50, choices=[
        ('nutrition', 'Nutrition'),
        ('fitness', 'Fitness'),
        ('mental_health', 'Mental Health'),
        ('recipes', 'Recipes'),
        ('wellness', 'Wellness'),
        ('tips', 'Health Tips'),
    ], default='nutrition')
    tags = models.CharField(max_length=300, blank=True, help_text="Comma-separated tags")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    views_count = models.IntegerField(default=0)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

    class Meta:
        db_table = 'blog_posts'
        ordering = ['-published_at', '-created_at']
