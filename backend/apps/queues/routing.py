"""
WebSocket URL routing for the queues app.
"""

from django.urls import re_path

from .consumers import QueueConsumer

websocket_urlpatterns = [
    re_path(
        r"^ws/queue/(?P<doctor_id>[0-9a-f-]+)/(?P<queue_date>\d{4}-\d{2}-\d{2})/$",
        QueueConsumer.as_asgi(),
    ),
]