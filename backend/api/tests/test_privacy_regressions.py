"""
Regression tests for account-security and privacy rules.

Each test here pins down a specific rule (who can see or change what) so it
can't be silently undone by a later change.
"""
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from api.models import OnboardingProfile
from api.models.challenge import Challenge, ChallengeParticipant, VictoryReel
from api.models.gym import Gym, GymMembership

User = get_user_model()
STRONG_PW = 'c0rrect-Horse-battery!'


def _posted_reel(challenge, user, path, **kw):
    """A reel that has finished processing, as the feeds see it."""
    return VictoryReel.objects.create(
        challenge=challenge, user=user, video_file=path, processed_file=path,
        status=VictoryReel.STATUS_PROCESSED, **kw,
    )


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
        _posted_reel(self.gym_challenge, self.owner, 'victory_reels/owner.mp4', caption='mine')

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

    def test_gym_member_outside_challenge_cannot_see_reels_by_default(self):
        _auth(self.client, self.member)
        resp = self.client.get(reverse('victory-reels', args=[self.gym_challenge.id]))
        self.assertEqual(resp.status_code, 403)

        resp = self.client.get(reverse('gym-victory-reels', args=[self.gym.id]))
        self.assertEqual(resp.data['results'], [])

        resp = self.client.get(reverse('challenge-detail', args=[self.gym_challenge.id]))
        self.assertEqual(resp.status_code, 200)  # can still find and join it
        self.assertEqual(resp.data['victory_reels'], [])

    def test_gym_member_outside_challenge_cannot_see_leaderboard_or_feed(self):
        _auth(self.client, self.member)
        resp = self.client.get(reverse('challenge-leaderboard', args=[self.gym_challenge.id]))
        self.assertEqual(resp.status_code, 404)
        resp = self.client.get(reverse('challenge-feed', args=[self.gym_challenge.id]))
        self.assertEqual(resp.status_code, 403)


class PostToUnlockTest(APITestCase):
    """A participant who hasn't posted must not receive other people's videos."""

    def setUp(self):
        self.poster = User.objects.create_user('poster', password='x')
        self.lurker = User.objects.create_user('lurker', password='x')
        self.challenge = _challenge(self.poster)
        for u in (self.poster, self.lurker):
            ChallengeParticipant.objects.create(user=u, challenge=self.challenge)
        _posted_reel(self.challenge, self.poster, 'victory_reels/p.mp4', caption='secret',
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
        _posted_reel(self.challenge, self.lurker, 'victory_reels/l.mp4')
        _auth(self.client, self.lurker)
        resp = self.client.get(reverse('victory-reels', args=[self.challenge.id]))
        others = [r for r in resp.data['results'] if r['user'] == 'poster']
        self.assertFalse(others[0]['is_locked'])
        self.assertIsNotNone(others[0]['video'])


    def test_unlock_is_per_day(self):
        """Yesterday's post doesn't unlock today's feed (BeReal-style)."""
        mine = _posted_reel(self.challenge, self.lurker, 'victory_reels/l.mp4')
        VictoryReel.objects.filter(pk=mine.pk).update(
            created_at=timezone.now() - timedelta(days=1))
        _auth(self.client, self.lurker)
        resp = self.client.get(reverse('victory-reels', args=[self.challenge.id]))
        others = [r for r in resp.data['results'] if r['user'] == 'poster']
        self._assert_locked(others[0])

    def test_own_reel_never_locked(self):
        _auth(self.client, self.poster)
        resp = self.client.get(reverse('victory-reels', args=[self.challenge.id]))
        self.assertFalse(resp.data['results'][0]['is_locked'])

    def test_raw_video_list_only_returns_own_uploads(self):
        VictoryReel.objects.create(challenge=self.challenge, user=self.poster,
                                   video_file='victory_reels/p_raw.mp4')
        _auth(self.client, self.lurker)
        resp = self.client.get(reverse('challenge-video-list', args=[self.challenge.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['results'], [])


class ShareWithGymTest(APITestCase):
    """Opening up needs BOTH the coach (challenge.open_to_gym) and the athlete
    (reel.share_with_gym). Either one alone keeps the reel private."""

    def setUp(self):
        self.coach = User.objects.create_user('coach', password='x')
        self.athlete = User.objects.create_user('athlete', password='x')
        self.rookie = User.objects.create_user('rookie', password='x')   # joined, not posted
        self.member = User.objects.create_user('member', password='x')   # gym only
        self.outsider = User.objects.create_user('outsider2', password='x')
        self.gym = Gym.objects.create(name='Dojo', owner=self.coach)
        for u in (self.coach, self.athlete, self.rookie, self.member):
            GymMembership.objects.create(gym=self.gym, user=u)

    def _setup(self, open_to_gym, share):
        challenge = _challenge(self.coach, gym=self.gym, open_to_gym=open_to_gym)
        for u in (self.coach, self.athlete, self.rookie):
            ChallengeParticipant.objects.create(user=u, challenge=challenge)
        _posted_reel(challenge, self.athlete, 'victory_reels/a.mp4', caption='shared?',
                     share_with_gym=share)
        return challenge

    def _reels(self, user, challenge):
        _auth(self.client, user)
        return self.client.get(reverse('victory-reels', args=[challenge.id]))

    def test_both_opt_ins_share_with_gym_and_unposted_participants(self):
        challenge = self._setup(open_to_gym=True, share=True)
        for user in (self.member, self.rookie):
            resp = self._reels(user, challenge)
            self.assertEqual(resp.status_code, 200)
            reel = resp.data['results'][0]
            self.assertFalse(reel['is_locked'])
            self.assertIsNotNone(reel['video'])

        _auth(self.client, self.member)
        resp = self.client.get(reverse('gym-victory-reels', args=[self.gym.id]))
        self.assertEqual(len(resp.data['results']), 1)

    def test_athlete_opt_in_without_coach_stays_private(self):
        challenge = self._setup(open_to_gym=False, share=True)
        self.assertEqual(self._reels(self.member, challenge).status_code, 403)
        reel = self._reels(self.rookie, challenge).data['results'][0]
        self.assertTrue(reel['is_locked'])
        self.assertIsNone(reel['video'])

    def test_coach_open_without_athlete_opt_in_stays_private(self):
        challenge = self._setup(open_to_gym=True, share=False)
        resp = self._reels(self.member, challenge)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['results'], [])
        reel = self._reels(self.rookie, challenge).data['results'][0]
        self.assertTrue(reel['is_locked'])

        _auth(self.client, self.member)
        resp = self.client.get(reverse('gym-victory-reels', args=[self.gym.id]))
        self.assertEqual(resp.data['results'], [])

    def test_shared_reel_never_reaches_other_gyms(self):
        challenge = self._setup(open_to_gym=True, share=True)
        _auth(self.client, self.outsider)
        resp = self.client.get(reverse('victory-reels', args=[challenge.id]))
        self.assertEqual(resp.status_code, 403)

    def test_every_new_challenge_belongs_to_a_gym(self):
        GymMembership.objects.filter(gym=self.gym, user=self.coach).update(role='admin')
        _auth(self.client, self.coach)
        resp = self.client.post(reverse('coach-challenges'), {
            'title': 'No gym', 'challenge_type': 'Pushups',
            'start_date': str(date.today()), 'end_date': str(date.today()),
            'open_to_gym': True,
        }, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('gym', resp.data)


class UnprocessedUploadsStayOutOfFeedsTest(APITestCase):
    """An upload and its reel are one row. Until processing succeeds the row
    is the uploader's alone: no feed shows it, it doesn't unlock anything, and
    it doesn't score. A failed upload never becomes a reel."""

    def setUp(self):
        self.coach = User.objects.create_user('coach3', password='x')
        self.athlete = User.objects.create_user('athlete3', password='x')
        self.teammate = User.objects.create_user('teammate3', password='x')
        self.gym = Gym.objects.create(name='Box', owner=self.coach)
        for u in (self.coach, self.athlete, self.teammate):
            GymMembership.objects.create(gym=self.gym, user=u)
        # Both opt-ins set, so only the status can keep these out of feeds.
        self.challenge = _challenge(self.coach, gym=self.gym, open_to_gym=True)
        for u in (self.athlete, self.teammate):
            ChallengeParticipant.objects.create(user=u, challenge=self.challenge)
        for status in (VictoryReel.STATUS_UPLOADED, VictoryReel.STATUS_PROCESSING,
                       VictoryReel.STATUS_FAILED):
            VictoryReel.objects.create(
                challenge=self.challenge, user=self.athlete, status=status,
                video_file=f'victory_reels/{status}.mp4', share_with_gym=True,
            )

    def _feeds(self, user):
        _auth(self.client, user)
        return (
            self.client.get(reverse('victory-reels', args=[self.challenge.id])).data['results'],
            self.client.get(reverse('gym-victory-reels', args=[self.gym.id])).data['results'],
            self.client.get(reverse('challenge-detail', args=[self.challenge.id])).data['victory_reels'],
        )

    def test_unprocessed_uploads_are_in_no_feed(self):
        for user in (self.athlete, self.teammate, self.coach):
            for feed in self._feeds(user):
                self.assertEqual(feed, [])

    def test_unprocessed_upload_does_not_unlock_the_feed(self):
        _posted_reel(self.challenge, self.teammate, 'victory_reels/t.mp4')
        _auth(self.client, self.athlete)
        resp = self.client.get(reverse('victory-reels', args=[self.challenge.id]))
        self.assertTrue(resp.data['results'][0]['is_locked'])

    def test_unprocessed_uploads_do_not_score(self):
        _posted_reel(self.challenge, self.teammate, 'victory_reels/t.mp4', claimed_reps=5)
        _auth(self.client, self.teammate)
        resp = self.client.get(reverse('challenge-leaderboard', args=[self.challenge.id]))
        rows = {row['username']: row for row in resp.data}
        self.assertIsNone(rows['athlete3']['best'])
        self.assertEqual(rows['athlete3']['attempts'], 0)

    def test_owner_still_sees_their_uploads_and_status(self):
        _auth(self.client, self.athlete)
        resp = self.client.get(reverse('challenge-video-list', args=[self.challenge.id]))
        self.assertEqual(len(resp.data['results']), 3)

    def test_reels_cannot_be_created_without_an_upload(self):
        # The feed endpoint is read-only; the only way in is the upload, which
        # goes through processing.
        _auth(self.client, self.athlete)
        resp = self.client.post(reverse('victory-reels', args=[self.challenge.id]),
                                {'caption': 'skip the line'})
        self.assertEqual(resp.status_code, 405)


class CoachVisibilityTest(APITestCase):
    """Only the coaches assigned to a challenge see its attempts unlocked and
    review them. Being a coach or admin at the gym isn't enough."""

    def setUp(self):
        self.owner = User.objects.create_user('owner4', password='x')
        self.coach = User.objects.create_user('coach4', password='x')        # runs it
        self.other_coach = User.objects.create_user('coach4b', password='x')  # same gym, not assigned
        self.athlete = User.objects.create_user('athlete4', password='x')
        self.teammate = User.objects.create_user('teammate4', password='x')
        self.gym = Gym.objects.create(name='Box4', owner=self.owner)
        GymMembership.objects.create(gym=self.gym, user=self.owner, role='admin')
        GymMembership.objects.create(gym=self.gym, user=self.coach, role='coach')
        GymMembership.objects.create(gym=self.gym, user=self.other_coach, role='coach')
        for u in (self.athlete, self.teammate):
            GymMembership.objects.create(gym=self.gym, user=u)
        # The owner sets it up; coach4 runs it and doesn't take part.
        self.challenge = _challenge(self.owner, gym=self.gym)
        self.challenge.coaches.add(self.coach)
        for u in (self.athlete, self.teammate):
            ChallengeParticipant.objects.create(user=u, challenge=self.challenge)
        self.reel = _posted_reel(self.challenge, self.athlete, 'victory_reels/a4.mp4',
                                 caption='mine', detected_reps=8, claimed_reps=12)

    def _reels(self, user):
        _auth(self.client, user)
        return self.client.get(reverse('victory-reels', args=[self.challenge.id]))

    def test_assigned_coach_sees_reels_unlocked(self):
        resp = self._reels(self.coach)
        self.assertEqual(resp.status_code, 200)
        reel = resp.data['results'][0]
        self.assertFalse(reel['is_locked'])
        self.assertEqual(reel['claimed_reps'], 12)

    def test_assigned_coach_who_takes_part_sees_reels_without_posting(self):
        ChallengeParticipant.objects.create(user=self.coach, challenge=self.challenge)
        self.assertFalse(self._reels(self.coach).data['results'][0]['is_locked'])

    def test_unassigned_gym_coach_and_admin_see_nothing(self):
        for user in (self.other_coach, self.owner):
            self.assertEqual(self._reels(user).status_code, 403, user.username)

    def test_creating_a_challenge_does_not_make_you_its_coach(self):
        self.assertFalse(self.challenge.coaches.filter(pk=self.owner.pk).exists())

    def test_participant_still_locked_until_they_post(self):
        self.assertTrue(self._reels(self.teammate).data['results'][0]['is_locked'])

    def test_locked_reel_hides_the_coach_ruling(self):
        self.reel.verified_reps = 10
        self.reel.review_note = 'two were short'
        self.reel.reviewed_at = timezone.now()
        self.reel.save()
        reel = self._reels(self.teammate).data['results'][0]
        self.assertTrue(reel['is_locked'])
        self.assertIsNone(reel['verified_reps'])
        self.assertIsNone(reel['review_note'])
        self.assertIsNone(reel['reviewed_at'])

    def test_review_list_only_has_challenges_you_run(self):
        for user in (self.other_coach, self.owner):
            _auth(self.client, user)
            resp = self.client.get(reverse('coach-reviews'), {'show': 'all'})
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.data['results'], [], user.username)
        _auth(self.client, self.coach)
        resp = self.client.get(reverse('coach-reviews'))
        self.assertEqual([r['id'] for r in resp.data['results']], [str(self.reel.id)])

    def test_only_assigned_coaches_can_review(self):
        for user in (self.other_coach, self.owner):
            _auth(self.client, user)
            resp = self.client.post(reverse('coach-review', args=[self.reel.id]),
                                    {'verified_reps': 99})
            self.assertEqual(resp.status_code, 404, user.username)
        self.reel.refresh_from_db()
        self.assertIsNone(self.reel.verified_reps)

    def test_unprocessed_upload_cannot_be_reviewed_or_listed(self):
        pending = VictoryReel.objects.create(
            challenge=self.challenge, user=self.teammate, video_file='victory_reels/p4.mp4',
            status=VictoryReel.STATUS_PROCESSING, detected_reps=1, claimed_reps=9)
        _auth(self.client, self.coach)
        resp = self.client.get(reverse('coach-reviews'), {'show': 'all'})
        self.assertNotIn(str(pending.id), [r['id'] for r in resp.data['results']])
        resp = self.client.post(reverse('coach-review', args=[pending.id]), {'verified_reps': 3})
        self.assertEqual(resp.status_code, 404)


class CoachSectionAccessTest(APITestCase):
    """The coach section, and creating challenges, are for gym coaches and
    admins only. Members (the general public) get a 403 everywhere in it."""

    def setUp(self):
        self.owner = User.objects.create_user('owner6', password='x')
        self.member = User.objects.create_user('member6', password='x')
        self.gym = Gym.objects.create(name='Box6', owner=self.owner)
        GymMembership.objects.create(gym=self.gym, user=self.owner, role='admin')
        GymMembership.objects.create(gym=self.gym, user=self.member)
        self.challenge = _challenge(self.owner, gym=self.gym)
        self.challenge.coaches.add(self.owner)

    def _payload(self, gym):
        return {'title': 'T', 'challenge_type': 'Pushups', 'gym': str(gym.id),
                'start_date': str(date.today()), 'end_date': str(date.today())}

    def test_members_are_kept_out_of_the_coach_section(self):
        _auth(self.client, self.member)
        for url in (reverse('coach-challenges'), reverse('coach-reviews'),
                    reverse('coach-challenge', args=[self.challenge.id]),
                    reverse('coach-gym-staff', args=[self.gym.id])):
            self.assertEqual(self.client.get(url).status_code, 403, url)
        me = self.client.get(reverse('coach-me')).data
        self.assertFalse(me['has_coach_access'])

    def test_members_cannot_create_challenges(self):
        _auth(self.client, self.member)
        resp = self.client.post(reverse('coach-challenges'), self._payload(self.gym), format='json')
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(Challenge.objects.count(), 1)

    def test_coaching_one_gym_does_not_let_you_create_at_another(self):
        other = Gym.objects.create(name='Elsewhere', owner=self.member)
        GymMembership.objects.create(gym=other, user=self.member, role='admin')
        _auth(self.client, self.member)   # an admin, but at the other gym
        resp = self.client.post(reverse('coach-challenges'), self._payload(self.gym), format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('gym', resp.data)

    def test_members_cannot_be_made_coaches_of_a_challenge(self):
        _auth(self.client, self.owner)
        payload = {**self._payload(self.gym), 'coach_ids': [self.member.id]}
        resp = self.client.post(reverse('coach-challenges'), payload, format='json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('coach_ids', resp.data)

    def test_only_admins_change_roles(self):
        coach = User.objects.create_user('coach6', password='x')
        GymMembership.objects.create(gym=self.gym, user=coach, role='coach')
        _auth(self.client, coach)
        resp = self.client.patch(
            reverse('coach-gym-member-role', args=[self.gym.id, self.member.id]),
            {'role': 'coach'}, format='json')
        self.assertEqual(resp.status_code, 403)
        _auth(self.client, self.member)
        resp = self.client.patch(
            reverse('coach-gym-member-role', args=[self.gym.id, self.member.id]),
            {'role': 'admin'}, format='json')
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(GymMembership.objects.get(user=self.member).role, 'member')


class DemoVideoVisibilityTest(APITestCase):
    """A demo is the coach's content: anyone who can see the challenge can
    watch it; only its coaches (and gym admins) change it; a private gym's
    demos stay inside the gym."""

    def setUp(self):
        self.coach = User.objects.create_user('coach5', password='x')
        self.other_coach = User.objects.create_user('coach5b', password='x')
        self.member = User.objects.create_user('member5', password='x')
        self.stranger = User.objects.create_user('stranger5', password='x')
        self.gym = Gym.objects.create(name='Box5', owner=self.coach)
        GymMembership.objects.create(gym=self.gym, user=self.coach, role='coach')
        GymMembership.objects.create(gym=self.gym, user=self.other_coach, role='coach')
        GymMembership.objects.create(gym=self.gym, user=self.member)
        self.challenge = _challenge(self.coach, gym=self.gym)
        self.challenge.coaches.add(self.coach)
        from api.models.challenge import ChallengeDemo
        ChallengeDemo.objects.create(challenge=self.challenge, movement='Pushups',
                                     video_url='https://example.com/pushup', created_by=self.coach)
        self.url = reverse('coach-demo', args=[self.challenge.id, 'Pushups'])

    def test_gym_member_can_watch_before_joining(self):
        _auth(self.client, self.member)
        resp = self.client.get(reverse('challenge-demos', args=[self.challenge.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data[0]['video_url'], 'https://example.com/pushup')

    def test_outside_the_gym_demo_is_not_found(self):
        _auth(self.client, self.stranger)
        resp = self.client.get(reverse('challenge-demos', args=[self.challenge.id]))
        self.assertEqual(resp.status_code, 404)

    def test_athletes_and_unassigned_coaches_cannot_change_the_demo(self):
        ChallengeParticipant.objects.create(user=self.member, challenge=self.challenge)
        for user, code in ((self.member, 403), (self.stranger, 403), (self.other_coach, 404)):
            _auth(self.client, user)
            resp = self.client.put(self.url, {'video_url': 'https://example.com/mine'},
                                   format='json')
            self.assertEqual(resp.status_code, code, user.username)
            self.assertEqual(self.client.delete(self.url).status_code, code, user.username)
        self.assertEqual(self.challenge.demos.get().video_url, 'https://example.com/pushup')
