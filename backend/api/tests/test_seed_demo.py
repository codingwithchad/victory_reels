from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.models.challenge import Challenge, ChallengeParticipant
from api.models.gym import Gym, GymMembership


@override_settings(DEBUG=True)
class SeedDemoTest(TestCase):
    def seed(self, *args):
        call_command('seed_demo', *args, stdout=StringIO())

    def test_creates_gym_members_and_active_challenges(self):
        self.seed()
        gym = Gym.objects.get(name='Victory Demo Gym')
        self.assertEqual(GymMembership.objects.filter(gym=gym).count(), 4)
        roles = dict(GymMembership.objects.filter(gym=gym).values_list('user__username', 'role'))
        self.assertEqual(roles, {'demo': 'admin', 'coach': 'coach', 'alex': 'member', 'sam': 'member'})
        for challenge in Challenge.objects.filter(gym=gym):
            self.assertEqual(sorted(challenge.coaches.values_list('username', flat=True)),
                             ['coach', 'demo'])
        challenges = Challenge.objects.filter(gym=gym)
        self.assertEqual(
            sorted(challenges.values_list('challenge_type', flat=True)),
            ['Plank', 'Pushups', 'Squats'],
        )
        self.assertEqual(ChallengeParticipant.objects.filter(challenge__gym=gym).count(), 9)

    def test_running_twice_does_not_duplicate(self):
        self.seed()
        self.seed()
        self.assertEqual(Gym.objects.filter(name='Victory Demo Gym').count(), 1)
        self.assertEqual(get_user_model().objects.filter(username='demo').count(), 1)
        self.assertEqual(Challenge.objects.count(), 3)
        self.assertEqual(ChallengeParticipant.objects.count(), 9)

    def test_demo_user_can_log_in_with_given_password(self):
        self.seed('--password', 'Another-demo-pass-7')
        resp = APIClient().post(
            '/api/token/',
            {'username': 'demo', 'password': 'Another-demo-pass-7'},
            format='json',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn('access', resp.data)

    @override_settings(DEBUG=False)
    def test_refuses_without_debug(self):
        with self.assertRaises(CommandError):
            self.seed()
        self.assertFalse(get_user_model().objects.filter(username='demo').exists())
