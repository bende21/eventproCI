from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

def send_event_status_notification(event):
    channel_layer = get_channel_layer()
    group_name = f"event_{event.id}"
    
    async_to_sync(channel_layer.group_send)(
        group_name,
        {
            "type": "event_notification",
            "message": {
                "type": "status_change",
                "event_id": event.id,
                "event_title": event.title,
                "new_status": event.status,
                "message": f"Le statut de l'événement '{event.title}' a été mis à jour à '{event.status}'."
            }
        }
    )

def send_capacity_update_notification(event):
    channel_layer = get_channel_layer()
    group_name = f"event_{event.id}"
    
    from tickets.models import TicketReservation
    reserved_count = TicketReservation.objects.filter(
        ticket_category__event=event,
        is_cancelled=False
    ).count()
    available_seats = max(0, event.max_capacity - reserved_count)

    async_to_sync(channel_layer.group_send)(
        group_name,
        {
            "type": "event_notification",
            "message": {
                "type": "capacity_update",
                "event_id": event.id,
                "event_title": event.title,
                "max_capacity": event.max_capacity,
                "available_seats": available_seats,
                "message": f"Le nombre de places disponibles pour '{event.title}' est maintenant de {available_seats}."
            }
        }
    )
