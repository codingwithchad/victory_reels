"""The coach section: gym roles, creating and running challenges, the shared
review list, the depth standard, and demo videos. (Who-can-see rules are
pinned in test_privacy_regressions.py.)"""
import os
import shutil
import tempfile
from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from api.models.challenge import Challenge, ChallengeDemo, ChallengeParticipant, VictoryReel
from api.models.gym import Gym, GymMembership

User = get_user_model()


def _auth(client, user):
    client.credentials(
        HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(user).access_token}'
    )


def _reel(challenge, user, claimed=None, detected=None, **kw):
    return VictoryReel.objects.create(
        challenge=challenge, user=user, video_file='victory_reels/x.mp4',
        processed_file='processed_videos/x.mp4', status=VictoryReel.STATUS_PROCESSED,
        claimed_reps=claimed, detected_reps=detected, **kw,
    )


class GymSetup(APITestCase):
    """A gym with its owner (admin), two coaches and four athletes."""

    def setUp(self):
        self.admin = User.objects.create_user('admin', password='x')
        self.coach = User.objects.create_user('coach', password='x')
        self.coach2 = User.objects.create_user('coach2', password='x')
        self.athletes = [User.objects.create_user(f'a{i}', password='x') for i in range(4)]
        self.gym = Gym.objects.create(name='Box', owner=self.admin)
        GymMembership.objects.create(gym=self.gym, user=self.admin, role='admin')
        GymMembership.objects.create(gym=self.gym, user=self.coach, role='coach')
        GymMembership.objects.create(gym=self.gym, user=self.coach2, role='coach')
        for a in self.athletes:
            GymMembership.objects.create(gym=self.gym, user=a)

    def payload(self, **kw):
        data = {
            'title': 'Pushup week', 'challenge_type': 'Pushups', 'gym': str(self.gym.id),
            'start_date': str(date.today()), 'end_date': str(date.today()),
            'max_participants': 4,
        }
        data.update(kw)
        return data

    def create(self, user, **kw):
        _auth(self.client, user)
        return self.client.post(reverse('coach-challenges'), self.payload(**kw), format='json')

    def challenge(self, coaches=(), **kw):
        challenge = Challenge.objects.create(
            title=kw.pop('title', 'C'), challenge_type=kw.pop('challenge_type', 'Pushups'),
            start_date=date.today(), end_date=date.today(), created_by=self.admin,
            max_participants=4, gym=self.gym, **kw,
        )
        challenge.coaches.add(*coaches)
        return challenge


class CoachAccessTest(GymSetup):
    def test_starting_a_gym_makes_you_its_admin(self):
        newbie = User.objects.create_user('newbie', password='x')
        _auth(self.client, newbie)
        self.assertFalse(self.client.get(reverse('coach-me')).data['has_coach_access'])
        resp = self.client.post(reverse('gym-create'), {'name': 'Garage Gym'}, format='json')
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['my_role'], 'admin')
        me = self.client.get(reverse('coach-me')).data
        self.assertTrue(me['has_coach_access'])
        self.assertEqual(me['gyms'][0]['role'], 'admin')

    def test_joining_a_gym_makes_you_a_member(self):
        joiner = User.objects.create_user('joiner', password='x')
        _auth(self.client, joiner)
        resp = self.client.post(reverse('gym-join'), {'invite_code': self.gym.invite_code})
        self.assertEqual(resp.data['my_role'], 'member')

    def test_admin_promotes_a_member_to_coach(self):
        _auth(self.client, self.admin)
        url = reverse('coach-gym-member-role', args=[self.gym.id, self.athletes[0].id])
        resp = self.client.patch(url, {'role': 'coach'}, format='json')
        self.assertEqual(resp.status_code, 200)
        _auth(self.client, self.athletes[0])
        self.assertTrue(self.client.get(reverse('coach-me')).data['has_coach_access'])

    def test_demoting_a_coach_takes_them_off_challenges(self):
        challenge = self.challenge(coaches=[self.coach, self.coach2])
        _auth(self.client, self.admin)
        url = reverse('coach-gym-member-role', args=[self.gym.id, self.coach.id])
        self.client.patch(url, {'role': 'member'}, format='json')
        self.assertEqual(list(challenge.coaches.all()), [self.coach2])

    def test_owner_stays_admin(self):
        _auth(self.client, self.admin)
        url = reverse('coach-gym-member-role', args=[self.gym.id, self.admin.id])
        resp = self.client.patch(url, {'role': 'coach'}, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_staff_list_shows_roles(self):
        _auth(self.client, self.coach)
        resp = self.client.get(reverse('coach-gym-staff', args=[self.gym.id]))
        roles = {m['username']: m['role'] for m in resp.data}
        self.assertEqual(roles['admin'], 'admin')
        self.assertEqual(roles['coach2'], 'coach')
        self.assertEqual(roles['a0'], 'member')


class ChallengeCreationTest(GymSetup):
    def test_coach_creates_and_runs_it(self):
        resp = self.create(self.coach)
        self.assertEqual(resp.status_code, 201, resp.data)
        self.assertEqual([c['username'] for c in resp.data['coaches']], ['coach'])
        # Taking part is off unless asked for.
        self.assertFalse(ChallengeParticipant.objects.exists())

    def test_creator_can_take_part(self):
        resp = self.create(self.coach, join_as_participant=True)
        self.assertTrue(ChallengeParticipant.objects.filter(
            user=self.coach, challenge_id=resp.data['id']).exists())

    def test_admin_creates_it_for_other_coaches_to_run(self):
        resp = self.create(self.admin, coach_ids=[self.coach.id, self.coach2.id])
        self.assertEqual(resp.status_code, 201, resp.data)
        challenge = Challenge.objects.get(id=resp.data['id'])
        self.assertEqual(challenge.created_by, self.admin)
        self.assertEqual(sorted(challenge.coaches.values_list('username', flat=True)),
                         ['coach', 'coach2'])

    def test_coach_list_is_what_you_run_and_admins_see_the_gym(self):
        mine = self.challenge(coaches=[self.coach], title='Mine')
        self.challenge(coaches=[self.coach2], title='Theirs')
        _auth(self.client, self.coach)
        titles = [c['title'] for c in self.client.get(reverse('coach-challenges')).data['results']]
        self.assertEqual(titles, ['Mine'])
        _auth(self.client, self.admin)
        titles = [c['title'] for c in self.client.get(reverse('coach-challenges')).data['results']]
        self.assertEqual(sorted(titles), ['Mine', 'Theirs'])
        self.assertIsNotNone(mine)

    def test_coached_challenges_are_not_in_the_athlete_list(self):
        self.challenge(coaches=[self.coach])
        _auth(self.client, self.coach)
        self.assertEqual(self.client.get(reverse('user-challenges')).data['results'], [])

    def test_reassign_coaches(self):
        challenge = self.challenge(coaches=[self.coach])
        _auth(self.client, self.admin)
        url = reverse('coach-challenge', args=[challenge.id])
        resp = self.client.patch(url, {'coach_ids': [self.coach2.id]}, format='json')
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(list(challenge.coaches.all()), [self.coach2])
        resp = self.client.patch(url, {'coach_ids': []}, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_unassigned_coach_cannot_manage_it(self):
        challenge = self.challenge(coaches=[self.coach])
        _auth(self.client, self.coach2)
        resp = self.client.patch(reverse('coach-challenge', args=[challenge.id]),
                                 {'coach_ids': [self.coach2.id]}, format='json')
        self.assertEqual(resp.status_code, 404)

    def test_coach_can_join_later_and_leave_again(self):
        challenge = self.challenge(coaches=[self.coach])
        _auth(self.client, self.coach)
        self.assertEqual(self.client.post(reverse('challenge-join', args=[challenge.id])).status_code, 201)
        self.assertEqual(self.client.delete(reverse('challenge-leave', args=[challenge.id])).status_code, 204)
        self.assertTrue(challenge.coaches.filter(pk=self.coach.pk).exists())

    def test_non_participant_coach_is_not_on_the_leaderboard_and_cannot_upload(self):
        challenge = self.challenge(coaches=[self.coach])
        ChallengeParticipant.objects.create(user=self.athletes[0], challenge=challenge)
        _auth(self.client, self.coach)
        resp = self.client.get(reverse('challenge-leaderboard', args=[challenge.id]))
        self.assertEqual([row['username'] for row in resp.data], ['a0'])
        video = SimpleUploadedFile('a.mp4', b'x', content_type='video/mp4')
        resp = self.client.post(reverse('challenge-video-upload', args=[challenge.id]),
                                {'video_file': video}, format='multipart')
        self.assertEqual(resp.status_code, 403)

    def test_coaches_send_invites_athletes_do_not(self):
        challenge = self.challenge(coaches=[self.coach])
        ChallengeParticipant.objects.create(user=self.athletes[0], challenge=challenge)
        _auth(self.client, self.athletes[0])
        resp = self.client.post(reverse('challenge-invite', args=[challenge.id]),
                                {'user_id': self.athletes[1].id}, format='json')
        self.assertEqual(resp.status_code, 403)
        _auth(self.client, self.coach)
        resp = self.client.post(reverse('challenge-invite', args=[challenge.id]),
                                {'user_id': self.athletes[1].id}, format='json')
        self.assertEqual(resp.status_code, 201)


class DepthStandardTest(GymSetup):
    def test_default_depth_when_unset(self):
        resp = self.create(self.coach)
        self.assertIsNone(resp.data['depth_angle'])
        self.assertEqual(resp.data['effective_depth_angle'], 95)

    def test_coach_sets_a_stricter_depth_athletes_see_it(self):
        resp = self.create(self.coach, depth_angle=80)
        self.assertEqual(resp.status_code, 201, resp.data)
        _auth(self.client, self.athletes[0])
        detail = self.client.get(reverse('challenge-detail', args=[resp.data['id']])).data
        self.assertEqual(detail['effective_depth_angle'], 80)

    def test_squat_default(self):
        resp = self.create(self.coach, challenge_type='Squats')
        self.assertEqual(resp.data['effective_depth_angle'], 110)

    def test_depth_out_of_range_is_rejected(self):
        for angle in (40, 150):
            resp = self.create(self.coach, depth_angle=angle)
            self.assertEqual(resp.status_code, 400, angle)
            self.assertIn('depth_angle', resp.data)

    def test_plank_has_no_depth(self):
        self.assertEqual(self.create(self.coach, challenge_type='Plank', depth_angle=90).status_code, 400)
        plank = self.challenge(coaches=[self.coach], challenge_type='Plank')
        resp = self.client.patch(reverse('coach-challenge', args=[plank.id]),
                                 {'depth_angle': 90}, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_coach_changes_the_depth_later(self):
        challenge = self.challenge(coaches=[self.coach])
        _auth(self.client, self.coach)
        resp = self.client.patch(reverse('coach-challenge', args=[challenge.id]),
                                 {'depth_angle': 85}, format='json')
        self.assertEqual(resp.status_code, 200, resp.data)
        challenge.refresh_from_db()
        self.assertEqual(challenge.depth_angle, 85)


class SharedReviewListTest(GymSetup):
    def setUp(self):
        super().setUp()
        self.c = self.challenge(coaches=[self.coach, self.coach2])
        for a in self.athletes:
            ChallengeParticipant.objects.create(user=a, challenge=self.c)

    def _list(self, user, **params):
        _auth(self.client, user)
        resp = self.client.get(reverse('coach-reviews'), params)
        self.assertEqual(resp.status_code, 200)
        return resp.data

    def test_mismatch_is_flagged_and_a_match_is_not(self):
        # A fourth athlete would be "top" too, so give the top three high
        # matching scores and check the low scorers.
        mismatch = _reel(self.c, self.athletes[0], claimed=5, detected=3)
        for i, a in enumerate(self.athletes[1:]):
            _reel(self.c, a, claimed=50 + i, detected=50 + i)
        match = _reel(self.c, self.athletes[1], claimed=4, detected=4)
        flagged = {r['id']: r for r in self._list(self.coach)['results']}
        self.assertEqual(flagged[str(mismatch.id)]['review_reasons'], ['mismatch'])
        self.assertEqual(flagged[str(mismatch.id)]['challenge_title'], 'C')
        self.assertNotIn(str(match.id), flagged)

    def test_counter_saw_nothing_counts_as_a_mismatch(self):
        _reel(self.c, self.athletes[0], claimed=10, detected=None)
        self.assertIn('mismatch', self._list(self.coach)['results'][0]['review_reasons'])

    def test_no_claim_is_not_a_mismatch(self):
        self.assertFalse(_reel(self.c, self.athletes[0], claimed=None, detected=7).counts_disagree)

    def test_top_three_athletes_best_attempts_are_flagged(self):
        reels = {a.username: _reel(self.c, a, claimed=10 * (i + 1), detected=10 * (i + 1))
                 for i, a in enumerate(self.athletes)}
        weaker = _reel(self.c, self.athletes[3], claimed=1, detected=1)
        flagged = {r['id']: r['review_reasons'] for r in self._list(self.coach)['results']}
        self.assertEqual(set(flagged), {str(reels[n].id) for n in ('a1', 'a2', 'a3')})
        self.assertTrue(all(reasons == ['top'] for reasons in flagged.values()))
        self.assertNotIn(str(weaker.id), flagged)

    def test_one_list_shared_by_the_coaches(self):
        reel = _reel(self.c, self.athletes[0], claimed=12, detected=8)
        self.assertEqual(self._list(self.coach2)['flagged_count'], 1)
        _auth(self.client, self.coach)
        with patch('api.notifications.send_push'):
            resp = self.client.post(reverse('coach-review', args=[reel.id]),
                                    {'verified_reps': 10, 'review_note': 'two were short'})
        self.assertEqual(resp.status_code, 200, resp.data)
        # Gone from the other coach's list too.
        self.assertEqual(self._list(self.coach2)['results'], [])
        everything = self._list(self.coach2, show='all')['results']
        self.assertEqual(everything[0]['reviewed_by'], 'coach')
        self.assertEqual(everything[0]['verified_reps'], 10)

    def test_list_spans_challenges_and_filters_by_one(self):
        other = self.challenge(coaches=[self.coach], title='Other')
        ChallengeParticipant.objects.create(user=self.athletes[0], challenge=other)
        _reel(self.c, self.athletes[0], claimed=5, detected=3)
        _reel(other, self.athletes[0], claimed=5, detected=3)
        self.assertEqual(len(self._list(self.coach)['results']), 2)
        only = self._list(self.coach, challenge=str(other.id))['results']
        self.assertEqual([r['challenge_title'] for r in only], ['Other'])
        _auth(self.client, self.coach2)
        resp = self.client.get(reverse('coach-reviews'), {'challenge': str(other.id)})
        self.assertEqual(resp.status_code, 404)

    @patch('api.notifications.send_push')
    def test_review_tells_the_athlete(self, send_push):
        reel = _reel(self.c, self.athletes[0], claimed=12, detected=8)
        _auth(self.client, self.coach)
        self.client.post(reverse('coach-review', args=[reel.id]), {'verified_reps': 10})
        send_push.assert_called_once()
        self.assertEqual(send_push.call_args.kwargs['user'], self.athletes[0])
        self.assertIn('counted 10', send_push.call_args.kwargs['body'])

    def test_ruling_changes_the_top_ranking(self):
        from api.views.coach_views import top_attempt_ids
        cheat = _reel(self.c, self.athletes[0], claimed=100, detected=100)
        _auth(self.client, self.coach)
        with patch('api.notifications.send_push'):
            self.client.post(reverse('coach-review', args=[cheat.id]), {'verified_reps': 0})
        for i, a in enumerate(self.athletes[1:]):
            _reel(self.c, a, claimed=10 + i, detected=10 + i)
        self.assertNotIn(cheat.id, top_attempt_ids(self.c))

    def test_review_rejects_bad_counts(self):
        reel = _reel(self.c, self.athletes[0], claimed=5, detected=3)
        _auth(self.client, self.coach)
        for bad in ({}, {'verified_reps': -1}, {'verified_reps': 'ten'}):
            resp = self.client.post(reverse('coach-review', args=[reel.id]), bad)
            self.assertEqual(resp.status_code, 400, bad)

    def test_bad_show_value(self):
        _auth(self.client, self.coach)
        resp = self.client.get(reverse('coach-reviews'), {'show': 'everything'})
        self.assertEqual(resp.status_code, 400)

    def test_challenge_list_counts_what_needs_review(self):
        _reel(self.c, self.athletes[0], claimed=5, detected=3)
        _auth(self.client, self.coach)
        row = self.client.get(reverse('coach-challenges')).data['results'][0]
        self.assertEqual(row['flagged_count'], 1)

    @patch('api.notifications.send_push')
    def test_every_coach_is_told_about_a_mismatch(self, send_push):
        from api.notifications import notify_reel_posted
        notify_reel_posted(_reel(self.c, self.athletes[0], claimed=12, detected=8))
        told = {c.kwargs['user'] for c in send_push.call_args_list
                if c.kwargs['data']['type'] == 'reel_needs_review'}
        self.assertEqual(told, {self.coach, self.coach2})

    @patch('api.notifications.send_push')
    def test_no_one_is_told_when_counts_agree(self, send_push):
        from api.notifications import notify_reel_posted
        notify_reel_posted(_reel(self.c, self.athletes[0], claimed=8, detected=8))
        self.assertFalse([c for c in send_push.call_args_list
                          if c.kwargs['data']['type'] == 'reel_needs_review'])


class DemoVideoTest(GymSetup):
    def setUp(self):
        super().setUp()
        self.media = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media)
        self.override.enable()
        self.c = self.challenge(coaches=[self.coach])
        ChallengeParticipant.objects.create(user=self.athletes[0], challenge=self.c)
        self.url = reverse('coach-demo', args=[self.c.id, 'Pushups'])
        _auth(self.client, self.coach)

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def _video(self, name='demo.mp4'):
        return SimpleUploadedFile(name, b'fake video', content_type='video/mp4')

    def test_coach_uploads_a_demo_video(self):
        resp = self.client.put(self.url, {'video_file': self._video()}, format='multipart')
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertIn('demo_videos/', resp.data['video'])
        self.assertEqual(resp.data['video_url'], '')

    def test_coach_links_a_demo(self):
        resp = self.client.put(self.url, {'video_url': 'https://youtu.be/abc'}, format='json')
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertIsNone(resp.data['video'])

    def test_gym_admin_can_set_it_without_running_it(self):
        _auth(self.client, self.admin)
        resp = self.client.put(self.url, {'video_url': 'https://youtu.be/abc'}, format='json')
        self.assertEqual(resp.status_code, 200)

    def test_one_demo_per_movement_replaces_the_old_one(self):
        self.client.put(self.url, {'video_file': self._video()}, format='multipart')
        old = ChallengeDemo.objects.get().video_file.path
        self.client.put(self.url, {'video_url': 'https://youtu.be/abc'}, format='json')
        self.assertEqual(ChallengeDemo.objects.count(), 1)
        self.assertFalse(os.path.exists(old))

    def test_athlete_sees_demo_on_the_challenge(self):
        self.client.put(self.url, {'video_url': 'https://youtu.be/abc'}, format='json')
        _auth(self.client, self.athletes[0])
        detail = self.client.get(reverse('challenge-detail', args=[self.c.id])).data
        self.assertEqual(detail['demos'][0]['movement'], 'Pushups')
        self.assertEqual(detail['demos'][0]['video_url'], 'https://youtu.be/abc')

    def test_needs_exactly_one_source(self):
        self.assertEqual(self.client.put(self.url, {}, format='json').status_code, 400)
        resp = self.client.put(self.url, {'video_file': self._video(),
                                          'video_url': 'https://youtu.be/abc'}, format='multipart')
        self.assertEqual(resp.status_code, 400)

    def test_rejects_non_web_links_and_non_video_files(self):
        resp = self.client.put(self.url, {'video_url': 'javascript:alert(1)'}, format='json')
        self.assertEqual(resp.status_code, 400)
        resp = self.client.put(self.url, {'video_file': self._video('x.exe')}, format='multipart')
        self.assertEqual(resp.status_code, 400)

    def test_movement_must_be_in_the_challenge(self):
        url = reverse('coach-demo', args=[self.c.id, 'Squats'])
        resp = self.client.put(url, {'video_url': 'https://youtu.be/abc'}, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_coach_removes_the_demo(self):
        self.client.put(self.url, {'video_file': self._video()}, format='multipart')
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertFalse(ChallengeDemo.objects.exists())


class ParticipantLimitTest(GymSetup):
    def test_up_to_twelve(self):
        self.assertEqual(self.create(self.coach, max_participants=12).status_code, 201)
        resp = self.create(self.coach, max_participants=13)
        self.assertEqual(resp.status_code, 400)
        self.assertIn('max_participants', resp.data)

    def test_full_challenge_refuses_joins(self):
        challenge = self.challenge(coaches=[self.coach])
        challenge.max_participants = 1
        challenge.save()
        ChallengeParticipant.objects.create(user=self.athletes[0], challenge=challenge)
        _auth(self.client, self.athletes[1])
        resp = self.client.post(reverse('challenge-join', args=[challenge.id]))
        self.assertEqual(resp.status_code, 400)


class ScalesTest(GymSetup):
    """The coach section's lists cost a fixed number of queries, however many
    challenges and attempts there are, and the review list is paginated."""

    def _queries(self, url, user, **params):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        _auth(self.client, user)
        with CaptureQueriesContext(connection) as ctx:
            resp = self.client.get(url, params)
        self.assertEqual(resp.status_code, 200)
        return len(ctx.captured_queries), resp

    def _add(self, n_challenges, reels_each):
        for i in range(n_challenges):
            c = self.challenge(coaches=[self.coach, self.coach2], title=f'C{i}')
            for a in self.athletes:
                ChallengeParticipant.objects.create(user=a, challenge=c)
            for j in range(reels_each):
                _reel(c, self.athletes[j % 4], claimed=j + 2, detected=j)

    def test_challenge_list_queries_do_not_grow_with_challenges(self):
        self._add(1, 3)
        small, _ = self._queries(reverse('coach-challenges'), self.coach)
        self._add(6, 3)
        large, resp = self._queries(reverse('coach-challenges'), self.coach)
        self.assertEqual(small, large)
        self.assertEqual(resp.data['count'], 7)
        self.assertTrue(all(row['flagged_count'] == 3 for row in resp.data['results']))

    def test_review_list_queries_do_not_grow_with_attempts(self):
        self._add(1, 2)
        small, _ = self._queries(reverse('coach-reviews'), self.coach)
        self._add(3, 8)
        large, resp = self._queries(reverse('coach-reviews'), self.coach)
        self.assertEqual(small, large)
        self.assertEqual(resp.data['flagged_count'], 2 + 3 * 8)

    def test_review_list_is_paginated_oldest_first(self):
        self._add(3, 10)   # 30 mismatches
        _auth(self.client, self.coach)
        first = self.client.get(reverse('coach-reviews')).data
        self.assertEqual(first['count'], 30)
        self.assertEqual(len(first['results']), 20)
        self.assertIsNotNone(first['next'])
        times = [r['created_at'] for r in first['results']]
        self.assertEqual(times, sorted(times))
        second = self.client.get(reverse('coach-reviews'), {'page': 2}).data
        self.assertEqual(len(second['results']), 10)

    def test_sql_mismatch_rule_matches_the_model(self):
        from api.views.coach_views import MISMATCH_Q
        c = self.challenge(coaches=[self.coach])
        cases = [(None, None), (None, 5), (5, None), (5, 5), (5, 3), (0, None), (0, 0)]
        reels = [_reel(c, self.athletes[0], claimed=cl, detected=de) for cl, de in cases]
        in_sql = set(VictoryReel.objects.filter(challenge=c).filter(MISMATCH_Q)
                     .values_list('id', flat=True))
        self.assertEqual(in_sql, {r.id for r in reels if r.counts_disagree})
