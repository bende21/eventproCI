import json
from channels.generic.websocket import AsyncWebsocketConsumer

class EventNotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.event_id = self.scope['url_route']['kwargs']['event_id']
        self.group_name = f"event_{self.event_id}"

        # Rejoindre le groupe WebSocket de l'événement
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )

        await self.accept()

    async def disconnect(self, close_code):
        # Quitter le groupe WebSocket de l'événement
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )

    # Réception d'un message envoyé par le Channel Layer
    async def event_notification(self, event):
        # Envoyer le message au client WebSocket
        await self.send(text_data=json.dumps(event['message']))
