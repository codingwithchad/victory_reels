from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from api.models.friendrequest import FriendRequest
from api.models.friendship import Friendship

User = get_user_model()


class FriendRequestTests(APITestCase):
    def setUp(self):
        # Create users
        self.user1 = User.objects.create_user(username='user1', password='password')
        self.user2 = User.objects.create_user(username='user2', password='password')
        self.user3 = User.objects.create_user(username='user3', password='password')  # Non-friend

        # Generate tokens
        refresh = RefreshToken.for_user(self.user1)
        self.user1_token = str(refresh.access_token)

        refresh = RefreshToken.for_user(self.user2)
        self.user2_token = str(refresh.access_token)

    def test_send_friend_request(self):
        """
        Test sending a friend request from user1 to user2.
        """
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.user1_token}')
        response = self.client.post('/api/friends/request/', {'receiver': self.user2.id})
        self.assertEqual(response.status_code, 201)  # Test successful creation
        self.assertEqual(FriendRequest.objects.count(), 1)
        self.assertEqual(FriendRequest.objects.first().sender, self.user1)

    def test_send_friend_request_to_self(self):
        """
        Test that a user cannot send a friend request to themselves.
        """
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.user1_token}')
        response = self.client.post('/api/friends/request/', {'receiver': self.user1.id})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Cannot send a friend request to yourself", response.data['error'])

    def test_duplicate_friend_request(self):
        """
        Test that a duplicate friend request cannot be sent.
        """
        FriendRequest.objects.create(sender=self.user1, receiver=self.user2)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.user1_token}')
        response = self.client.post('/api/friends/request/', {'receiver': self.user2.id})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Friend request already sent", response.data['error'])

    def test_accept_friend_request(self):
        """
        Test accepting a friend request by the receiver.
        """
        friend_request = FriendRequest.objects.create(sender=self.user1, receiver=self.user2)

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.user2_token}')
        response = self.client.patch(f'/api/friends/manage/{friend_request.id}/', {'action': 'accept'})
        self.assertEqual(response.status_code, 200)

        # Verify the friend request status and Friendship creation
        friend_request.refresh_from_db()
        self.assertEqual(friend_request.status, 'accepted')
        self.assertEqual(Friendship.objects.count(), 1)
        self.assertTrue(
            Friendship.objects.filter(user1=self.user1, user2=self.user2).exists()
        )

    def test_decline_friend_request(self):
        """
        Test declining a friend request by the receiver.
        """
        friend_request = FriendRequest.objects.create(sender=self.user1, receiver=self.user2)

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.user2_token}')
        response = self.client.patch(f'/api/friends/manage/{friend_request.id}/', {'action': 'decline'})
        self.assertEqual(response.status_code, 200)

        # Verify the friend request status
        friend_request.refresh_from_db()
        self.assertEqual(friend_request.status, 'rejected')

    def test_manage_friend_request_invalid_action(self):
        """
        Test that an invalid action raises an error when managing a friend request.
        """
        friend_request = FriendRequest.objects.create(sender=self.user1, receiver=self.user2)

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.user2_token}')
        response = self.client.patch(f'/api/friends/manage/{friend_request.id}/', {'action': 'invalid'})
        self.assertEqual(response.status_code, 400)
        self.assertIn("Invalid action", response.data['error'])

    def test_list_friends(self):
        """
        Test listing friends for a user.
        """
        # Create friendships
        Friendship.objects.create(user1=self.user1, user2=self.user2)

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.user1_token}')
        response = self.client.get('/api/friends/list/')
        self.assertEqual(response.status_code, 200)
        results = response.data['results']
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['friend'], self.user2.username)

    def test_remove_friend(self):
        Friendship.objects.create(user1=self.user1, user2=self.user2)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.user1_token}')
        response = self.client.delete(f'/api/friends/{self.user2.id}/remove/')
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Friendship.objects.exists())

    def test_search_does_not_match_email_substrings(self):
        """Partial email search would let anyone enumerate users by domain."""
        self.user2.email = 'user2@example.com'
        self.user2.save()
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.user1_token}')
        partial = self.client.get('/api/friends/search/', {'q': '@example.com'})
        self.assertEqual(partial.data['results'], [])
        exact = self.client.get('/api/friends/search/', {'q': 'user2@example.com'})
        self.assertEqual([u['username'] for u in exact.data['results']], ['user2'])
