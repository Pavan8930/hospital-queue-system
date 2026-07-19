"""
WebSocket consumer for the live queue.
Each connection joins a "room" (Channels group) scoped to one
doctor's queue on one date — e.g. all clients watching Dr. Smith's
queue for 2026-07-20 are in the same group, and any queue change
gets broadcast to everyone in that group instantly.
"""

import json

from channels.generic.websocket import AsyncWebsocketConsumer


class QueueConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        if not self.scope["user"].is_authenticated:
            await self.close(code=4001)  # custom code: unauthenticated
            return

        self.doctor_id = self.scope["url_route"]["kwargs"]["doctor_id"]
        self.queue_date = self.scope["url_route"]["kwargs"]["queue_date"]
        self.group_name = f"queue_{self.doctor_id}_{self.queue_date}"

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data):
        # This consumer is push-only from the server's side — clients
        # don't need to send data, so incoming messages are ignored.
        pass

    async def queue_update(self, event):
        """
        Handler for messages sent to this group with type "queue.update"
        (Channels converts the dot to an underscore when routing to a
        matching method name). Forwards the event's data to the
        connected WebSocket client as JSON.
        """
        await self.send(text_data=json.dumps(event["data"]))