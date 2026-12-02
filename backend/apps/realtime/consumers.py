import json

from channels.generic.websocket import AsyncWebsocketConsumer


class HealthConsumer(AsyncWebsocketConsumer):
    """Minimal WebSocket consumer to verify Django Channels connectivity."""

    async def connect(self) -> None:
        await self.accept()
        await self.send(
            text_data=json.dumps(
                {
                    "type": "health",
                    "status": "connected",
                    "service": "CitizenConnect Realtime",
                }
            )
        )

    async def receive(self, text_data: str | None = None, bytes_data: bytes | None = None) -> None:
        if text_data:
            await self.send(text_data=json.dumps({"type": "echo", "payload": text_data}))
