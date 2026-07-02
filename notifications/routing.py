from django.urls import re_path
from .consumers import EventNotificationConsumer

websocket_urlpatterns = [
    re_path(r'^ws/events/(?P<event_id>\d+)/$', EventNotificationConsumer.as_asgi()),
]
