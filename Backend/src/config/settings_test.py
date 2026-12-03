"""Test settings using SQLite for automated verification without touching MySQL."""
from config.settings import *  # noqa

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

SECURE_SSL_REDIRECT = False
