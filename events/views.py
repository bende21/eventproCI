from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, Sum
from .models import Event
from .serializers import EventSerializer
from .permissions import IsOrganizerOrReadOnly

class EventViewSet(viewsets.ModelViewSet):
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    permission_classes = (IsOrganizerOrReadOnly,)

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated:
            if user.is_admin_role():
                return Event.objects.all().order_by('-date')
            elif user.is_organizer_role():
                # Retours ses propres événements (y compris brouillons) + événements publiés/annulés/terminés des autres
                return Event.objects.filter(
                    Q(organizer=user) | ~Q(status=Event.STATUS_DRAFT)
                ).order_by('-date')
        # Utilisateur non authentifié ou simple participant : uniquement événements publiés/annulés/terminés
        return Event.objects.exclude(status=Event.STATUS_DRAFT).order_by('-date')

    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user)

    def perform_update(self, serializer):
        old_event = self.get_object()
        old_status = old_event.status
        event = serializer.save()
        if old_status != event.status:
            # Déclencher la notification en temps réel pour le changement de statut
            try:
                from notifications.utils import send_event_status_notification
                send_event_status_notification(event)
            except Exception as e:
                # Éviter de bloquer l'API si le broker Redis a un problème
                pass

    @action(detail=True, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def dashboard(self, request, pk=None):
        event = self.get_object()
        # Seul l'organisateur de l'événement ou un admin peut voir le dashboard
        if event.organizer != request.user and not request.user.is_admin_role():
            return Response(
                {"detail": "Vous n'êtes pas autorisé à accéder au tableau de bord de cet événement."},
                status=status.HTTP_403_FORBIDDEN
            )

        from tickets.models import TicketReservation

        # Filtrer uniquement les réservations actives (non annulées)
        active_reservations = TicketReservation.objects.filter(
            ticket_category__event=event,
            is_cancelled=False
        ).select_related('user', 'ticket_category')

        total_sold = active_reservations.count()
        total_revenue = active_reservations.aggregate(
            revenue=Sum('ticket_category__price')
        )['revenue'] or 0

        participants = [
            {
                'username': res.user.username,
                'email': res.user.email,
                'ticket_category': res.ticket_category.name,
                'ticket_code': str(res.ticket_code),
                'payment_status': res.payment_status,
                'reserved_at': res.reserved_at
            }
            for res in active_reservations
        ]

        return Response({
            'event_id': event.id,
            'event_title': event.title,
            'total_sold': total_sold,
            'total_revenue': float(total_revenue),
            'participants': participants
        })
