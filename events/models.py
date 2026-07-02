from django.db import models
from django.conf import settings

class Event(models.Model):
    STATUS_DRAFT = 'brouillon'
    STATUS_PUBLISHED = 'publié'
    STATUS_CANCELLED = 'annulé'
    STATUS_FINISHED = 'terminé'

    STATUS_CHOICES = (
        (STATUS_DRAFT, 'Brouillon'),
        (STATUS_PUBLISHED, 'Publié'),
        (STATUS_CANCELLED, 'Annulé'),
        (STATUS_FINISHED, 'Terminé'),
    )

    title = models.CharField(max_length=255)
    description = models.TextField()
    date = models.DateTimeField()
    location = models.CharField(max_length=255)
    max_capacity = models.PositiveIntegerField()
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='organized_events'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_DRAFT
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title
