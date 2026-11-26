"""URL routing for communication pages."""
from django.urls import path
from . import views

app_name = 'communication'

urlpatterns = [
    path('', views.chat_view, name='chat'),
    path('messages/', views.messages_view, name='messages'),
]
