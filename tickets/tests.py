from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from events.models import Event
from tickets.models import TicketCategory, TicketReservation
from django.utils import timezone

User = get_user_model()

class TicketAPITests(APITestCase):
    def setUp(self):
        # Création des utilisateurs
        self.organizer = User.objects.create_user(username='org', password='pass123', role=User.ROLE_ORGANIZER)
        self.other_org = User.objects.create_user(username='other_org', password='pass123', role=User.ROLE_ORGANIZER)
        self.participant = User.objects.create_user(username='part', password='pass123', role=User.ROLE_PARTICIPANT)

        # Création des événements
        self.published_event = Event.objects.create(
            title="Concert de Zouglou",
            description="Concert",
            date=timezone.now() + timezone.timedelta(days=2),
            location="Yopougon",
            max_capacity=5,  # Capacité maximale volontairement basse pour le test de saturation
            organizer=self.organizer,
            status=Event.STATUS_PUBLISHED
        )
        self.draft_event = Event.objects.create(
            title="Brouillon",
            description="Brouillon",
            date=timezone.now() + timezone.timedelta(days=2),
            location="Cocody",
            max_capacity=100,
            organizer=self.organizer,
            status=Event.STATUS_DRAFT
        )

        # URLs
        self.category_list_url = reverse('ticket-category-list')
        self.reservation_list_url = reverse('ticket-reservation-list')
        self.reservation_cancel_url = lambda pk: reverse('ticket-reservation-cancel', kwargs={'pk': pk})

    def test_only_event_organizer_can_create_ticket_category(self):
        """Tester que seul l'organisateur de l'événement peut créer des catégories de billets."""
        # Non-organisateur
        self.client.force_authenticate(user=self.other_org)
        data = {
            'event': self.published_event.id,
            'name': 'VIP',
            'price': '50000.00',
            'quota': 10
        }
        response = self.client.post(self.category_list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        # Organisateur de l'événement
        self.client.force_authenticate(user=self.organizer)
        response = self.client.post(self.category_list_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_reservation_requires_published_event(self):
        """Tester que la réservation de billet nécessite un événement publié."""
        # Création catégorie pour le brouillon
        self.client.force_authenticate(user=self.organizer)
        cat_data = {'event': self.draft_event.id, 'name': 'Standard', 'price': '10000.00', 'quota': 50}
        cat_resp = self.client.post(self.category_list_url, cat_data, format='json')
        cat_id = cat_resp.data['id']

        # Réservation par le participant
        self.client.force_authenticate(user=self.participant)
        res_data = {'ticket_category': cat_id}
        response = self.client.post(self.reservation_list_url, res_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Les réservations ne sont autorisées que pour les événements publiés", str(response.data))

    def test_reservation_lifecycle_and_quota_limits(self):
        """Tester le cycle de réservation, l'UUID et les limites de quota."""
        # 1. Création de la catégorie de billets
        self.client.force_authenticate(user=self.organizer)
        cat_data = {'event': self.published_event.id, 'name': 'VIP', 'price': '25000.00', 'quota': 3}
        cat_resp = self.client.post(self.category_list_url, cat_data, format='json')
        cat_id = cat_resp.data['id']

        # 2. Réservation de billets jusqu'à la limite du quota (3 billets pour VIP)
        self.client.force_authenticate(user=self.participant)
        res_data = {'ticket_category': cat_id}

        # Reserver 3 billets
        res_ids = []
        for _ in range(3):
            resp = self.client.post(self.reservation_list_url, res_data, format='json')
            self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
            self.assertIsNotNone(resp.data['ticket_code'])
            res_ids.append(resp.data['id'])

        # 3. La 4ème réservation doit échouer car le quota VIP de la catégorie est de 3
        resp_fail = self.client.post(self.reservation_list_url, res_data, format='json')
        self.assertEqual(resp_fail.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Le quota de billets pour cette catégorie est atteint", str(resp_fail.data))

        # 4. Annuler une réservation
        cancel_resp = self.client.post(self.reservation_cancel_url(res_ids[0]))
        self.assertEqual(cancel_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(cancel_resp.data['is_cancelled'])

        # 5. La réservation doit être à nouveau possible car une place s'est libérée
        resp_retry = self.client.post(self.reservation_list_url, res_data, format='json')
        self.assertEqual(resp_retry.status_code, status.HTTP_201_CREATED)
