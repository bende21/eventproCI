from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from events.models import Event
from django.utils import timezone

User = get_user_model()

class EventAPITests(APITestCase):
    def setUp(self):
        # Création des utilisateurs
        self.admin = User.objects.create_user(username='admin', password='pass123', role=User.ROLE_ADMIN)
        self.organizer1 = User.objects.create_user(username='org1', password='pass123', role=User.ROLE_ORGANIZER)
        self.organizer2 = User.objects.create_user(username='org2', password='pass123', role=User.ROLE_ORGANIZER)
        self.participant = User.objects.create_user(username='part1', password='pass123', role=User.ROLE_PARTICIPANT)

        # Création des événements
        self.published_event = Event.objects.create(
            title="Concert de Jazz Abidjan",
            description="Super Concert",
            date=timezone.now() + timezone.timedelta(days=5),
            location="Palais de la Culture",
            max_capacity=500,
            organizer=self.organizer1,
            status=Event.STATUS_PUBLISHED
        )
        self.draft_event = Event.objects.create(
            title="Brouillon Event",
            description="Brouillon",
            date=timezone.now() + timezone.timedelta(days=10),
            location="Cocody",
            max_capacity=100,
            organizer=self.organizer1,
            status=Event.STATUS_DRAFT
        )

        self.list_url = reverse('event-list')
        self.detail_url = lambda pk: reverse('event-detail', kwargs={'pk': pk})
        self.dashboard_url = lambda pk: reverse('event-dashboard', kwargs={'pk': pk})

    def test_participant_cannot_create_event(self):
        """Tester qu'un simple participant ne peut pas créer d'événement."""
        self.client.force_authenticate(user=self.participant)
        data = {
            'title': "Nouvel Event",
            'description': "Desc",
            'date': (timezone.now() + timezone.timedelta(days=2)).isoformat(),
            'location': "Yopougon",
            'max_capacity': 200,
            'status': Event.STATUS_DRAFT
        }
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_organizer_can_create_event(self):
        """Tester qu'un organisateur peut créer un événement."""
        self.client.force_authenticate(user=self.organizer1)
        data = {
            'title': "Festival Ivoirien",
            'description': "Desc festival",
            'date': (timezone.now() + timezone.timedelta(days=2)).isoformat(),
            'location': "Marcory",
            'max_capacity': 300,
            'status': Event.STATUS_DRAFT
        }
        response = self.client.post(self.list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], "Festival Ivoirien")
        self.assertEqual(response.data['organizer']['username'], "org1")

    def test_participant_cannot_see_drafts(self):
        """Tester qu'un participant ne peut pas lister ou voir les brouillons."""
        # Liste
        self.client.force_authenticate(user=self.participant)
        response = self.client.get(self.list_url)
        self.assertEqual(len(response.data), 1)  # Seul l'événement publié
        self.assertEqual(response.data[0]['id'], self.published_event.id)

        # Détail
        resp_detail = self.client.get(self.detail_url(self.draft_event.id))
        self.assertEqual(resp_detail.status_code, status.HTTP_404_NOT_FOUND)

    def test_organizer_can_see_own_draft(self):
        """Tester qu'un organisateur peut voir ses propres brouillons."""
        self.client.force_authenticate(user=self.organizer1)
        response = self.client.get(self.detail_url(self.draft_event.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_organizer_cannot_modify_other_event(self):
        """Tester qu'un organisateur ne peut pas modifier un événement d'un autre organisateur."""
        self.client.force_authenticate(user=self.organizer2)
        response = self.client.put(self.detail_url(self.published_event.id), {'title': "Titre modifié"}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_dashboard_access_permissions(self):
        """Tester l'accès au tableau de bord selon l'utilisateur."""
        # Participant - interdit
        self.client.force_authenticate(user=self.participant)
        response = self.client.get(self.dashboard_url(self.published_event.id))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Autre organisateur - interdit
        self.client.force_authenticate(user=self.organizer2)
        response = self.client.get(self.dashboard_url(self.published_event.id))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Propriétaire - autorisé
        self.client.force_authenticate(user=self.organizer1)
        response = self.client.get(self.dashboard_url(self.published_event.id))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('total_sold', response.data)
        self.assertIn('total_revenue', response.data)
        self.assertIn('participants', response.data)
