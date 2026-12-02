from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from django.urls import reverse
from api.models.user.user import UserProfile

class UserProfileTests(APITestCase):
    def setUp(self):
        # Create a test user
        self.user = UserProfile.objects.create_user(username='testuser', password='password')
        
        # Generate a token for the test user
        refresh = RefreshToken.for_user(self.user)
        self.access_token = str(refresh.access_token)
        
        # Add the token to the client's Authorization header
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.access_token}')

    def test_get_user_profile(self):
        url = reverse('user-profile')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['username'], 'testuser')

    def test_update_user_profile(self):
        url = reverse('user-profile')
        response = self.client.patch(url, {'bio': 'Updated bio'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['bio'], 'Updated bio')
