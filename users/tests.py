from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status

User = get_user_model()

class UserAuthTests(APITestCase):
    def setUp(self):
        self.signup_url = reverse('auth_signup')
        self.login_url = reverse('token_obtain_pair')
        self.me_url = reverse('auth_me')
        self.user_data = {
            'username': 'testparticipant',
            'email': 'participant@example.com',
            'password': 'StrongPassword123',
            'first_name': 'Test',
            'last_name': 'Participant',
            'role': User.ROLE_PARTICIPANT
        }

    def test_user_signup(self):
        """Tester l'inscription d'un nouvel utilisateur."""
        response = self.client.post(self.signup_url, self.user_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.count(), 1)
        user = User.objects.get()
        self.assertEqual(user.username, 'testparticipant')
        self.assertEqual(user.role, User.ROLE_PARTICIPANT)

    def test_user_login(self):
        """Tester la connexion et la génération de jetons JWT."""
        # Créer d'abord l'utilisateur
        self.client.post(self.signup_url, self.user_data, format='json')
        
        # Tenter la connexion
        login_data = {
            'username': 'testparticipant',
            'password': 'StrongPassword123'
        }
        response = self.client.post(self.login_url, login_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_get_me_profile(self):
        """Tester la récupération du profil de l'utilisateur connecté via JWT."""
        # Créer et connecter l'utilisateur
        self.client.post(self.signup_url, self.user_data, format='json')
        login_data = {
            'username': 'testparticipant',
            'password': 'StrongPassword123'
        }
        login_resp = self.client.post(self.login_url, login_data, format='json')
        access_token = login_resp.data['access']

        # Requête vers /me/ avec le jeton Bearer
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        response = self.client.get(self.me_url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'testparticipant')
        self.assertEqual(response.data['role'], User.ROLE_PARTICIPANT)
