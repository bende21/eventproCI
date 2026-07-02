import uuid
from django.db import models
from django.conf import settings
from events.models import Event

class TicketCategory(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='ticket_categories'
    )
    name = models.CharField(max_length=100)  # Standard, VIP, Catégorie étudiant
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quota = models.PositiveIntegerField()

    class Meta:
        unique_together = ('event', 'name')

    def __str__(self):
        return f"{self.event.title} - {self.name}"

class TicketReservation(models.Model):
    PAYMENT_PENDING = 'pending'
    PAYMENT_PAID = 'paid'
    PAYMENT_CANCELLED = 'cancelled'

    PAYMENT_CHOICES = (
        (PAYMENT_PENDING, 'En attente'),
        (PAYMENT_PAID, 'Payé'),
        (PAYMENT_CANCELLED, 'Annulé'),
    )

    ticket_category = models.ForeignKey(
        TicketCategory,
        on_delete=models.CASCADE,
        related_name='reservations'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reservations'
    )
    ticket_code = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    reserved_at = models.DateTimeField(auto_now_add=True)
    is_cancelled = models.BooleanField(default=False)
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_CHOICES,
        default=PAYMENT_PAID
    )

    def __str__(self):
        return f"Reservation {self.ticket_code} pour {self.user.username}"
