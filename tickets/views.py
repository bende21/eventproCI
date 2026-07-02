from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction
from rest_framework.exceptions import ValidationError
from .models import TicketCategory, TicketReservation
from .serializers import TicketCategorySerializer, TicketReservationSerializer
from .permissions import IsOrganizerOfCategoryOrReadOnly
from events.models import Event
from notifications.utils import send_capacity_update_notification

class TicketCategoryViewSet(viewsets.ModelViewSet):
    queryset = TicketCategory.objects.all()
    serializer_class = TicketCategorySerializer
    permission_classes = (IsOrganizerOfCategoryOrReadOnly,)

    def perform_create(self, serializer):
        event = serializer.validated_data['event']
        if event.organizer != self.request.user and not self.request.user.is_admin_role():
            raise ValidationError("Vous n'êtes pas l'organisateur de cet événement.")
        serializer.save()

class TicketReservationViewSet(viewsets.ModelViewSet):
    queryset = TicketReservation.objects.all()
    serializer_class = TicketReservationSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        user = self.request.user
        if user.is_admin_role():
            return TicketReservation.objects.all().order_by('-reserved_at')
        return TicketReservation.objects.filter(user=user).order_by('-reserved_at')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category = serializer.validated_data['ticket_category']

        try:
            with transaction.atomic():
                # Verrouiller la catégorie de billets pour éviter les réservations concurrentes dépassées
                locked_category = TicketCategory.objects.select_for_update().get(pk=category.pk)
                event = locked_category.event

                # Vérifier si l'événement est publié
                if event.status != Event.STATUS_PUBLISHED:
                    raise ValidationError("Les réservations ne sont autorisées que pour les événements publiés.")

                # Vérifier si le quota de cette catégorie est atteint
                active_reservations = TicketReservation.objects.filter(
                    ticket_category=locked_category,
                    is_cancelled=False
                ).count()

                if active_reservations >= locked_category.quota:
                    raise ValidationError("Le quota de billets pour cette catégorie est atteint.")

                # Vérifier si la capacité totale de l'événement est atteinte
                total_event_reservations = TicketReservation.objects.filter(
                    ticket_category__event=event,
                    is_cancelled=False
                ).count()

                if total_event_reservations >= event.max_capacity:
                    raise ValidationError("La capacité maximale de cet événement est atteinte.")

                # Créer la réservation
                reservation = TicketReservation.objects.create(
                    ticket_category=locked_category,
                    user=request.user,
                    payment_status=TicketReservation.PAYMENT_PAID
                )

            # Déclencher la notification en temps réel pour la mise à jour des places disponibles
            try:
                send_capacity_update_notification(event)
            except Exception:
                pass

            response_serializer = self.get_serializer(reservation)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)

        except ValidationError as e:
            raise e
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def cancel(self, request, pk=None):
        reservation = self.get_object()

        # Vérifier que l'utilisateur est le propriétaire ou admin
        if reservation.user != request.user and not request.user.is_admin_role():
            return Response(
                {"detail": "Vous n'êtes pas autorisé à annuler cette réservation."},
                status=status.HTTP_403_FORBIDDEN
            )

        if reservation.is_cancelled:
            return Response(
                {"detail": "Cette réservation est déjà annulée."},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            reservation.is_cancelled = True
            reservation.payment_status = TicketReservation.PAYMENT_CANCELLED
            reservation.save()

        # Envoyer la notification temps réel après annulation
        try:
            send_capacity_update_notification(reservation.ticket_category.event)
        except Exception:
            pass

        serializer = self.get_serializer(reservation)
        return Response(serializer.data)
