"""ASGI config for NIRAMOY project with Django Channels WebSocket support."""
import os
import sys
from pathlib import Path
from django.core.asgi import get_asgi_application

SRC_DIR = Path(__file__).resolve().parent.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# Initialize Django ASGI application early before importing consumers
django_asgi_app = get_asgi_application()

from django.conf import settings  # noqa: E402
from channels.auth import AuthMiddlewareStack  # noqa: E402
from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402
from channels.security.websocket import OriginValidator  # noqa: E402
from modules.communication.routing import websocket_urlpatterns  # noqa: E402

_allowed_ws_origins = list(dict.fromkeys([
    *(getattr(settings, 'CORS_ALLOWED_ORIGINS', []) or []),
    *(f'https://{h}' for h in (getattr(settings, 'ALLOWED_HOSTS', []) or []) if h and h != '*'),
    *(f'http://{h}' for h in (getattr(settings, 'ALLOWED_HOSTS', []) or []) if h and h != '*'),
    'http://localhost:8000',
    'http://127.0.0.1:8000',
]))

application = ProtocolTypeRouter({
    'http': django_asgi_app,
    'websocket': OriginValidator(
        AuthMiddlewareStack(
            URLRouter(websocket_urlpatterns)
        ),
        _allowed_ws_origins,
    ),
})
