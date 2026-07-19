"""
ASGI config for the hospital queue system.

Routes HTTP requests to Django's normal request/response handling,
and WebSocket connections to Django Channels — specifically to the
queue app's consumers, which push live queue updates to connected
clients.
"""

import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

from django.core.asgi import get_asgi_application

django_asgi_app = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter

from apps.queues.middleware import JWTAuthMiddleware
from apps.queues.routing import websocket_urlpatterns


application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": JWTAuthMiddleware(
        URLRouter(websocket_urlpatterns)
    ),
})