from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from datetime import date
from api.models.challenge import Challenge, ChallengeFeed, ChallengeParticipant, VictoryReel
from api.models.friendship import Friendship


def _posted_reel(challenge, user, path, **kw):
    """A reel that has finished processing, as the feeds see it."""
    return VictoryReel.objects.create(
        challenge=challenge, user=user, video_file=path, processed_file=path,
        status=VictoryReel.STATUS_PROCESSED, **kw,
    )


User = get_user_model()

class FriendFeedTests(APITestCase):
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
        
        refresh = RefreshToken.for_user(self.user3)
        self.user3_token = str(refresh.access_token)

        # Create friendship between user1 and user2
        Friendship.objects.create(user1=self.user1, user2=self.user2)

        # Create a challenge
        self.challenge = Challenge.objects.create(
            title="Test Challenge", 
            description="Test description", 
            challenge_type="Pushups",
            start_date=date.today(),
            end_date=date.today(),
            created_by=self.user2
        )
        # Everyone is in the challenge, so the same-challenge visibility rule
        # passes and the test isolates the "friends only" filter.
        for u in (self.user1, self.user2, self.user3):
            ChallengeParticipant.objects.create(user=u, challenge=self.challenge)

        # A friend's post in a challenge user1 is NOT part of must stay hidden.
        self.private_challenge = Challenge.objects.create(
            title="Private", description="", challenge_type="Pushups",
            start_date=date.today(), end_date=date.today(), created_by=self.user2,
        )
        ChallengeParticipant.objects.create(user=self.user2, challenge=self.private_challenge)

        # Create feed posts
        ChallengeFeed.objects.create(
            challenge=self.challenge, user=self.user2, caption="User2's feed post"
        )
        ChallengeFeed.objects.create(
            challenge=self.challenge, user=self.user3, caption="User3's feed post"
        )

        # Create victory reels
        _posted_reel(self.challenge, self.user2, "video1.mp4", caption="User2's victory reel")
        _posted_reel(self.challenge, self.user3, "video2.mp4", caption="User3's victory reel")
        _posted_reel(self.private_challenge, self.user2, "video3.mp4", caption="private")
        ChallengeFeed.objects.create(
            challenge=self.private_challenge, user=self.user2, caption="private"
        )

    def test_friends_challenge_feed(self):
        """
        Test that user1 sees only friends' feed posts (user2) and not non-friends (user3).
        """
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.user1_token}')
        response = self.client.get('/api/challenges/friends/feed/')
        self.assertEqual(response.status_code, 200)
        results = response.data['results']
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['user'], self.user2.username)

    def test_friends_victory_reels(self):
        """
        Test that user1 sees only friends' victory reels (user2) and not non-friends (user3).
        """
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.user1_token}')
        response = self.client.get('/api/challenges/friends/victory-reels/')
        self.assertEqual(response.status_code, 200)
        results = response.data['results']
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['user'], self.user2.username)
