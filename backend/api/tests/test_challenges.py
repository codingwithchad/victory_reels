from rest_framework.test import APITestCase
from rest_framework import status
from api.models.challenge import Challenge
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken
from datetime import date, time
from api.models.challenge import ChallengeParticipant

class PublicChallengesViewTest(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='testuser', password='testpass')
        refresh = RefreshToken.for_user(self.user)
        self.access_token = str(refresh.access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.access_token}')
        
        self.challenge_active = Challenge.objects.create(
            title="Active Challenge",
            description="An active challenge",
            challenge_type="Pushups",
            reps_required=100,
            daily_reps_required=30,
            scoring_type="Unbroken Streak",
            start_date=date.today(),
            end_date=date.today(),
            start_time=time(6, 0),
            end_time=time(18, 0),
            duration=30,
            difficulty="Intermediate",
            max_participants=50,
            created_by=self.user
        )
        self.challenge_completed = Challenge.objects.create(
            title="Completed Challenge",
            description="A completed challenge",
            challenge_type="Pushups",
            reps_required=100,
            daily_reps_required=30,
            scoring_type="Unbroken Streak",
            start_date=date(2023, 10, 1),
            end_date=date(2023, 10, 31),
            start_time=time(6, 0),
            end_time=time(18, 0),
            duration=30,
            difficulty="Beginner",
            max_participants=20,
            created_by=self.user
        )
        # Add the user as a participant in the challenges
        ChallengeParticipant.objects.create(user=self.user, challenge=self.challenge_active)
        ChallengeParticipant.objects.create(user=self.user, challenge=self.challenge_completed)

    def test_list_active_challenges(self):
        response = self.client.get("/api/challenges/public/?status=active")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['title'], "Active Challenge")

    def test_list_completed_challenges(self):
        response = self.client.get("/api/challenges/public/?status=completed")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['title'], "Completed Challenge")

    def test_list_my_challenges(self):
        response = self.client.get("/api/challenges/my/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data['results']
        self.assertEqual(len(results), 2)
        self.assertIn(self.challenge_active.title, [challenge['title'] for challenge in results])
        self.assertIn(self.challenge_completed.title, [challenge['title'] for challenge in results])
