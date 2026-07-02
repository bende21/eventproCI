from rest_framework import serializers
from .models import Event
from users.serializers import UserSerializer

class EventSerializer(serializers.ModelSerializer):
    organizer = UserSerializer(read_only=True)
    available_seats = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Event
        fields = ('id', 'title', 'description', 'date', 'location', 'max_capacity', 'organizer', 'status', 'available_seats', 'created_at', 'updated_at')
        read_only_fields = ('id', 'organizer', 'created_at', 'updated_at')

    def get_available_seats(self, obj):
        from tickets.models import TicketReservation
        reserved_count = TicketReservation.objects.filter(
            ticket_category__event=obj,
            is_cancelled=False
        ).count()
        return max(0, obj.max_capacity - reserved_count)
