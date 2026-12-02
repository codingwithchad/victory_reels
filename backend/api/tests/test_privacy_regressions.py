"""
Regression tests for account-security and privacy rules.

Each test here pins down a specific rule (who can see or change what) so it
can't be silently undone by a later change.
"""
from datetime import date

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from api.models import OnboardingProfile
from api.models.challenge import Challenge, ChallengeParticipant, VictoryReel
from api.models.gym import Gym, GymMembership

User = get_user_model()
STRONG_PW = 'c0rrect-Horse-battery!'


def _auth(client, user):
    client.credentials(
        HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(user).access_token}'
    )


def _challenge(creator, gym=None, **kw):
    return Challenge.objects.create(
        title=kw.pop('title', 'C'), description='', challenge_type='Pushups',
        start_date=date.today(), end_date=date.today(), created_by=creator,
        max_participants=50, gym=gym, **kw,
    )


class OnboardingAccountSecurityTest(APITestCase):
    def setUp(self):
        cache.clear()

    def _onboard(self, username, email, password=STRONG_PW):
        sid = self.client.post(reverse('onboarding-initialize')).data['session_id']
        self.client.put(reverse('onboarding-details', args=[sid]),
                        {'name': 'Test', 'birthdate': '1990-01-01'})
        username_resp = self.client.put(reverse('onboarding-username', args=[sid]),
                                        {'username': username})
        finalize_resp = self.client.put(reverse('onboarding-finalize', args=[sid]),
                                        {'email': email, 'password': password})
        return sid, username_resp, finalize_resp

    def test_cannot_take_over_existing_account(self):
        """Onboarding with an existing username must never reset that user's password."""
        admin = User.objects.create_superuser('admin', 'admin@example.com', 'original-Pw-123!')
        _, username_resp, finalize_resp = self._onboard('admin', 'attacker@example.com')

        self.assertEqual(username_resp.status_code, 400)
        self.assertNotEqual(finalize_resp.status_code, 200)
        admin.refresh_from_db()
        self.assertTrue(admin.check_password('original-Pw-123!'))
        self.assertEqual(admin.email, 'admin@example.com')

    def test_username_check_is_case_insensitive(self):
        User.objects.create_user('chad', 'c@example.com', 'x')
        _, username_resp, _ = self._onboard('Chad', 'other@example.com')
        self.assertEqual(username_resp.status_code, 400)

    def test_password_is_never_persisted_on_onboarding_record(self):
        sid, _, finalize_resp = self._onboard('newbie', 'newbie@example.com')
        self.assertEqual(finalize_resp.status_code, 200)

        user = User.objects.get(username='newbie')
        self.assertTrue(user.check_password(STRONG_PW))
        columns = [c.name for c in connection.introspection.get_table_description(
            connection.cursor(), OnboardingProfile._meta.db_table)]
        self.assertNotIn('password', columns)

    def test_session_cannot_be_finalized_twice(self):
        sid, _, first = self._onboard('once', 'once@example.com')
        self.assertEqual(first.status_code, 200)
        again = self.client.put(reverse('onboarding-finalize', args=[sid]),
                                {'email': 'once@example.com', 'password': 'An0ther-pw!!'})
        self.assertEqual(again.status_code, 400)
        self.assertTrue(User.objects.get(username='once').check_password(STRONG_PW))

    def test_weak_password_rejected(self):
        _, _, finalize_resp = self._onboard('weakling', 'weak@example.com', password='password')
        self.assertEqual(finalize_resp.status_code, 400)
        self.assertFalse(User.objects.filter(username='weakling').exists())


class ChallengeVisibilityTest(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user('owner', password='x')
        self.member = User.objects.create_user('member', password='x')
        self.outsider = User.objects.create_user('outsider', password='x')
        self.gym = Gym.objects.create(name='Iron Temple', owner=self.owner)
        GymMembership.objects.create(gym=self.gym, user=self.owner)
        GymMembership.objects.create(gym=self.gym, user=self.member)

        self.gym_challenge = _challenge(self.owner, gym=self.gym, title='Gym only')
        ChallengeParticipant.objects.create(user=self.owner, challenge=self.gym_challenge)
        VictoryReel.objects.create(challenge=self.gym_challenge, user=self.owner,
                                   video='victory_reels/owner.mp4', caption='mine')

    def test_outsider_cannot_see_gym_challenge_detail_or_reels(self):
        _auth(self.client, self.outsider)
        resp = self.client.get(reverse('challenge-detail', args=[self.gym_challenge.id]))
        self.assertEqual(resp.status_code, 404)

    def test_outsider_cannot_join_gym_challenge(self):
        _auth(self.client, self.outsider)
        resp = self.client.post(reverse('challenge-join', args=[self.gym_challenge.id]))
        self.assertEqual(resp.status_code, 404)
        self.assertFalse(ChallengeParticipant.objects.filter(
            user=self.outsider, challenge=self.gym_challenge).exists())

    def test_public_list_hides_other_gyms_challenges(self):
        _auth(self.client, self.outsider)
        resp = self.client.get(reverse('public-challenges'), {'status': 'active'})
        self.assertEqual(resp.data['results'], [])

        _auth(self.client, self.member)
        resp = self.client.get(reverse('public-challenges'), {'status': 'active'})
        self.assertEqual([c['title'] for c in resp.data['results']], ['Gym only'])

    def test_outsider_cannot_see_leaderboard(self):
        _auth(self.client, self.outsider)
        resp = self.client.get(reverse('challenge-leaderboard', args=[self.gym_challenge.id]))
        self.assertEqual(resp.status_code, 404)

    def test_gym_member_sees_reels(self):
        _auth(self.client, self.member)
        resp = self.client.get(reverse('victory-reels', args=[self.gym_challenge.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertIsNotNone(resp.data['results'][0]['video'])


class PostToUnlockTest(APITestCase):
    """A participant who hasn't posted must not receive other people's videos."""

    def setUp(self):
        self.poster = User.objects.create_user('poster', password='x')
        self.lurker = User.objects.create_user('lurker', password='x')
        self.challenge = _challenge(self.poster)
        for u in (self.poster, self.lurker):
            ChallengeParticipant.objects.create(user=u, challenge=self.challenge)
        VictoryReel.objects.create(challenge=self.challenge, user=self.poster,
                                   video='victory_reels/p.mp4', caption='secret',
                                   detected_reps=30, rep_timestamps=[1.0, 2.0])

    def _assert_locked(self, reel):
        self.assertTrue(reel['is_locked'])
        self.assertIsNone(reel['video'])
        self.assertIsNone(reel['caption'])
        self.assertIsNone(reel['detected_reps'])
        self.assertEqual(reel['rep_timestamps'], [])

    def test_reels_endpoint_withholds_locked_video(self):
        _auth(self.client, self.lurker)
        resp = self.client.get(reverse('victory-reels', args=[self.challenge.id]))
        self._assert_locked(resp.data['results'][0])

    def test_challenge_detail_withholds_locked_video(self):
        _auth(self.client, self.lurker)
        resp = self.client.get(reverse('challenge-detail', args=[self.challenge.id]))
        self._assert_locked(resp.data['victory_reels'][0])

    def test_unlocks_after_posting(self):
        VictoryReel.objects.create(challenge=self.challenge, user=self.lurker,
                                   video='victory_reels/l.mp4')
        _auth(self.client, self.lurker)
        resp = self.client.get(reverse('victory-reels', args=[self.challenge.id]))
        others = [r for r in resp.data['results'] if r['user'] == 'poster']
        self.assertFalse(others[0]['is_locked'])
        self.assertIsNotNone(others[0]['video'])
