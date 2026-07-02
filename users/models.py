from django.db import models
from django.contrib.auth.models import AbstractUser

class User(AbstractUser):
    ROLE_ADMIN = 'admin'
    ROLE_ORGANIZER = 'organizer'
    ROLE_PARTICIPANT = 'participant'

    ROLE_CHOICES = (
        (ROLE_ADMIN, 'Administrateur'),
        (ROLE_ORGANIZER, 'Organisateur'),
        (ROLE_PARTICIPANT, 'Participant'),
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default=ROLE_PARTICIPANT
    )

    def is_admin_role(self):
        return self.role == self.ROLE_ADMIN or self.is_superuser

    def is_organizer_role(self):
        return self.role == self.ROLE_ORGANIZER or self.is_admin_role()

    def is_participant_role(self):
        return self.role == self.ROLE_PARTICIPANT or self.is_admin_role()
