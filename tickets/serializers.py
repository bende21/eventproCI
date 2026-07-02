from rest_framework import serializers
from .models import TicketCategory, TicketReservation
from events.serializers import EventSerializer

class TicketCategorySerializer(serializers.ModelSerializer):
    available_tickets = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = TicketCategory
        fields = ('id', 'event', 'name', 'price', 'quota', 'available_tickets')
        read_only_fields = ('id',)

    def get_available_tickets(self, obj):
        reserved = TicketReservation.objects.filter(
            ticket_category=obj,
            is_cancelled=False
        ).count()
        return max(0, obj.quota - reserved)

class TicketReservationSerializer(serializers.ModelSerializer):
    ticket_category_detail = TicketCategorySerializer(source='ticket_category', read_only=True)
    user_username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = TicketReservation
        fields = ('id', 'ticket_category', 'ticket_category_detail', 'user_username', 'ticket_code', 'reserved_at', 'is_cancelled', 'payment_status')
        read_only_fields = ('id', 'ticket_code', 'reserved_at', 'is_cancelled', 'payment_status')
