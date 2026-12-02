"""
Tests for Task 6: Rep logging
- POST /api/challenges/<id>/log-reps/
- GET  /api/challenges/<id>/my-progress/
- Streak calculation
- UserStatisticsView streak fix
"""
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from api.models.challenge import Challenge, ChallengeParticipant, RepLog

User = get_user_model()


def _make_challenge(user, **kwargs):
    defaults = dict(
        title='Test Challenge',
        challenge_type='Pushups',
        start_date=date.today(),
        end_date=date.today() + timedelta(days=30),
        max_participants=4,
        created_by=user,
    )
    defaults.update(kwargs)
    return Challenge.objects.create(**defaults)


class LogRepsViewTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='alice', password='pass')
        token = str(RefreshToken.for_user(self.user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        self.challenge = _make_challenge(self.user)
        ChallengeParticipant.objects.create(user=self.user, challenge=self.challenge)
        self.url = reverse('challenge-log-reps', args=[self.challenge.id])

    def test_log_reps_creates_entry(self):
        response = self.client.post(self.url, {'reps_completed': 25})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(RepLog.objects.filter(
            user=self.user, challenge=self.challenge).exists())

    def test_log_reps_updates_existing_entry_for_same_day(self):
        self.client.post(self.url, {'reps_completed': 20})
        response = self.client.post(self.url, {'reps_completed': 30})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['reps_completed'], 30)
        self.assertEqual(RepLog.objects.filter(
            user=self.user, challenge=self.challenge).count(), 1)

    def test_log_reps_rejects_zero(self):
        response = self.client.post(self.url, {'reps_completed': 0})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_log_reps_rejects_missing_field(self):
        response = self.client.post(self.url, {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_non_participant_cannot_log(self):
        other = User.objects.create_user(username='bob', password='pass')
        token = str(RefreshToken.for_user(other).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        response = self.client.post(self.url, {'reps_completed': 10})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_log_reps_with_explicit_date(self):
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        response = self.client.post(self.url, {
            'reps_completed': 15,
            'logged_at': yesterday,
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['logged_at'], yesterday)

    def test_log_reps_with_notes(self):
        response = self.client.post(self.url, {
            'reps_completed': 20,
            'notes': 'Felt strong today',
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['notes'], 'Felt strong today')


class MyProgressViewTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='carol', password='pass')
        token = str(RefreshToken.for_user(self.user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        self.challenge = _make_challenge(self.user, daily_reps_required=20)
        ChallengeParticipant.objects.create(user=self.user, challenge=self.challenge)
        self.url = reverse('challenge-my-progress', args=[self.challenge.id])

    def test_progress_empty(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['streak'], 0)
        self.assertEqual(response.data['total_reps'], 0)
        self.assertEqual(response.data['logs'], [])

    def test_progress_with_todays_log(self):
        RepLog.objects.create(
            user=self.user, challenge=self.challenge,
            reps_completed=30, logged_at=date.today())
        response = self.client.get(self.url)
        self.assertEqual(response.data['streak'], 1)
        self.assertEqual(response.data['total_reps'], 30)
        self.assertEqual(len(response.data['logs']), 1)

    def test_progress_streak_consecutive_days(self):
        for i in range(3):
            RepLog.objects.create(
                user=self.user, challenge=self.challenge,
                reps_completed=20,
                logged_at=date.today() - timedelta(days=i))
        response = self.client.get(self.url)
        self.assertEqual(response.data['streak'], 3)
        self.assertEqual(response.data['total_reps'], 60)

    def test_streak_breaks_on_gap(self):
        # Logged today and 2 days ago, but NOT yesterday → streak = 1
        RepLog.objects.create(
            user=self.user, challenge=self.challenge,
            reps_completed=10, logged_at=date.today())
        RepLog.objects.create(
            user=self.user, challenge=self.challenge,
            reps_completed=10,
            logged_at=date.today() - timedelta(days=2))
        response = self.client.get(self.url)
        self.assertEqual(response.data['streak'], 1)

    def test_progress_returns_daily_reps_required(self):
        response = self.client.get(self.url)
        self.assertEqual(response.data['daily_reps_required'], 20)


class UserStatisticsStreakTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='dave', password='pass')
        token = str(RefreshToken.for_user(self.user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        self.challenge = _make_challenge(self.user)
        ChallengeParticipant.objects.create(user=self.user, challenge=self.challenge)

    def test_statistics_streak_zero_with_no_logs(self):
        url = reverse('user-statistics')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['streak'], 0)

    def test_statistics_streak_counts_consecutive_days(self):
        for i in range(4):
            RepLog.objects.create(
                user=self.user, challenge=self.challenge,
                reps_completed=15,
                logged_at=date.today() - timedelta(days=i))
        url = reverse('user-statistics')
        response = self.client.get(url)
        self.assertEqual(response.data['streak'], 4)

    def test_statistics_streak_across_multiple_challenges(self):
        challenge2 = _make_challenge(self.user, title='Challenge 2')
        ChallengeParticipant.objects.create(user=self.user, challenge=challenge2)
        # Log in different challenges on consecutive days
        RepLog.objects.create(
            user=self.user, challenge=self.challenge,
            reps_completed=10, logged_at=date.today())
        RepLog.objects.create(
            user=self.user, challenge=challenge2,
            reps_completed=10,
            logged_at=date.today() - timedelta(days=1))
        url = reverse('user-statistics')
        response = self.client.get(url)
        self.assertEqual(response.data['streak'], 2)
