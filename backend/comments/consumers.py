import json

from channels.generic.websocket import AsyncJsonWebsocketConsumer

GROUP = "comments"


class CommentsConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        await self.channel_layer.group_add(GROUP, self.channel_name)
        await self.accept()
        await self.send_json({"type": "hello"})

    async def disconnect(self, code):
        await self.channel_layer.group_discard(GROUP, self.channel_name)

    async def comment_created(self, event):
        await self.send_json({"type": "comment.created", "comment": event["comment"]})

    async def receive_json(self, content, **kwargs):
        # echo for liveness
        await self.send_json({"type": "ack", "echo": content})
