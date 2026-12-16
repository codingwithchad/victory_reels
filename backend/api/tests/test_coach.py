"""Coach features: optional participation, review by exception, the depth
standard, and demo videos. (Who-can-see rules are pinned in
test_privacy_regressions.py.)"""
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

User = get_user_model()


def _auth(client, user):
    client.credentials(
        HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(user).access_token}'
    )


def _payload(**kw):
    data = {
        'title': 'Pushup week', 'challenge_type': 'Pushups',
        'start_date': str(date.today()), 'end_date': str(date.today()),
        'max_participants': 4,
    }
    data.update(kw)
    return data


def _challenge(creator, **kw):
    return Challenge.objects.create(
        title='C', challenge_type=kw.pop('challenge_type', 'Pushups'),
        start_date=date.today(), end_date=date.today(), created_by=creator,
        max_participants=4, **kw,
    )


def _reel(challenge, user, claimed=None, detected=None, **kw):
    return VictoryReel.objects.create(
        challenge=challenge, user=user, video_file='victory_reels/x.mp4',
        processed_file='processed_videos/x.mp4', status=VictoryReel.STATUS_PROCESSED,
        claimed_reps=claimed, detected_reps=detected, **kw,
    )


class CoachParticipationTest(APITestCase):
    def setUp(self):
        self.coach = User.objects.create_user('coach', password='x')
        _auth(self.client, self.coach)

    def test_creator_takes_part_by_default(self):
        resp = self.client.post(reverse('challenge-create'), _payload(), format='json')
        self.assertEqual(resp.status_code, 201, resp.data)
        self.assertTrue(ChallengeParticipant.objects.filter(
            user=self.coach, challenge_id=resp.data['id']).exists())
        self.assertTrue(resp.data['is_coach'])

    def test_creator_can_coach_without_taking_part(self):
        resp = self.client.post(reverse('challenge-create'),
                                _payload(join_as_participant=False), format='json')
        self.assertEqual(resp.status_code, 201, resp.data)
        self.assertFalse(ChallengeParticipant.objects.filter(
            user=self.coach, challenge_id=resp.data['id']).exists())

    def test_coached_challenge_is_in_my_challenges(self):
        resp = self.client.post(reverse('challenge-create'),
                                _payload(join_as_participant=False), format='json')
        mine = self.client.get(reverse('user-challenges')).data['results']
        self.assertEqual([c['id'] for c in mine], [resp.data['id']])
        self.assertTrue(mine[0]['is_coach'])

    def test_detail_says_coach_but_not_participant(self):
        challenge = _challenge(self.coach)
        resp = self.client.get(reverse('challenge-detail', args=[challenge.id]))
        self.assertTrue(resp.data['is_coach'])
        self.assertFalse(resp.data['is_participant'])

    def test_coach_can_join_later_and_leave_again(self):
        challenge = _challenge(self.coach)
        resp = self.client.post(reverse('challenge-join', args=[challenge.id]))
        self.assertEqual(resp.status_code, 201)
        resp = self.client.delete(reverse('challenge-leave', args=[challenge.id]))
        self.assertEqual(resp.status_code, 204)
        # Still the coach after leaving.
        resp = self.client.get(reverse('challenge-detail', args=[challenge.id]))
        self.assertTrue(resp.data['is_coach'])

    def test_non_participant_coach_is_not_on_the_leaderboard(self):
        challenge = _challenge(self.coach)
        athlete = User.objects.create_user('athlete', password='x')
        ChallengeParticipant.objects.create(user=athlete, challenge=challenge)
        resp = self.client.get(reverse('challenge-leaderboard', args=[challenge.id]))
        self.assertEqual([row['username'] for row in resp.data], ['athlete'])

    def test_non_participant_coach_cannot_upload_an_attempt(self):
        challenge = _challenge(self.coach)
        video = SimpleUploadedFile('a.mp4', b'x', content_type='video/mp4')
        resp = self.client.post(reverse('challenge-video-upload', args=[challenge.id]),
                                {'video_file': video}, format='multipart')
        self.assertEqual(resp.status_code, 403)


class DepthStandardTest(APITestCase):
    def setUp(self):
        self.coach = User.objects.create_user('coach', password='x')
        _auth(self.client, self.coach)

    def test_default_depth_when_unset(self):
        resp = self.client.post(reverse('challenge-create'), _payload(), format='json')
        self.assertIsNone(resp.data['depth_angle'])
        self.assertEqual(resp.data['effective_depth_angle'], 95)

    def test_coach_sets_a_stricter_depth(self):
        resp = self.client.post(reverse('challenge-create'), _payload(depth_angle=80), format='json')
        self.assertEqual(resp.status_code, 201, resp.data)
        detail = self.client.get(reverse('challenge-detail', args=[resp.data['id']])).data
        self.assertEqual(detail['depth_angle'], 80)
        self.assertEqual(detail['effective_depth_angle'], 80)

    def test_squat_default(self):
        resp = self.client.post(reverse('challenge-create'),
                                _payload(challenge_type='Squats'), format='json')
        self.assertEqual(resp.data['effective_depth_angle'], 110)

    def test_depth_out_of_range_is_rejected(self):
        for angle in (40, 150):
            resp = self.client.post(reverse('challenge-create'),
                                    _payload(depth_angle=angle), format='json')
            self.assertEqual(resp.status_code, 400, angle)
            self.assertIn('depth_angle', resp.data)

    def test_plank_has_no_depth(self):
        resp = self.client.post(reverse('challenge-create'),
                                _payload(challenge_type='Plank', depth_angle=90), format='json')
        self.assertEqual(resp.status_code, 400)
        resp = self.client.post(reverse('challenge-create'),
                                _payload(challenge_type='Plank'), format='json')
        self.assertIsNone(resp.data['effective_depth_angle'])


class ReviewQueueTest(APITestCase):
    def setUp(self):
        self.coach = User.objects.create_user('coach', password='x')
        self.challenge = _challenge(self.coach)
        self.athletes = [User.objects.create_user(f'a{i}', password='x') for i in range(5)]
        for a in self.athletes:
            ChallengeParticipant.objects.create(user=a, challenge=self.challenge)
        _auth(self.client, self.coach)

    def _queue(self, show='flagged'):
        resp = self.client.get(reverse('challenge-review-queue', args=[self.challenge.id]),
                               {'show': show})
        self.assertEqual(resp.status_code, 200)
        return resp.data

    def test_mismatch_is_flagged_and_match_is_not(self):
        # Everyone scores low except a top three, so only the mismatch is
        # flagged among the low scorers.
        mismatch = _reel(self.challenge, self.athletes[0], claimed=5, detected=3)
        match = _reel(self.challenge, self.athletes[1], claimed=4, detected=4)
        for i, a in enumerate(self.athletes[2:]):
            _reel(self.challenge, a, claimed=50 + i, detected=50 + i)
        ids = {r['id']: r for r in self._queue()['results']}
        self.assertIn(str(mismatch.id), ids)
        self.assertEqual(ids[str(mismatch.id)]['review_reasons'], ['mismatch'])
        self.assertNotIn(str(match.id), ids)

    def test_counter_saw_nothing_counts_as_a_mismatch(self):
        reel = _reel(self.challenge, self.athletes[0], claimed=10, detected=None)
        self.assertIn('mismatch', self._queue()['results'][0]['review_reasons'])
        self.assertEqual(self._queue()['results'][0]['id'], str(reel.id))

    def test_no_claim_is_not_a_mismatch(self):
        reel = _reel(self.challenge, self.athletes[0], claimed=None, detected=7)
        self.assertFalse(reel.counts_disagree)

    def test_top_three_athletes_best_attempts_are_flagged(self):
        reels = {}
        for i, a in enumerate(self.athletes):
            reels[a.username] = _reel(self.challenge, a, claimed=10 * (i + 1), detected=10 * (i + 1))
        # a4's weaker second attempt isn't their best, so it isn't "top".
        weaker = _reel(self.challenge, self.athletes[4], claimed=1, detected=1)
        flagged = {r['id']: r['review_reasons'] for r in self._queue()['results']}
        self.assertEqual(set(flagged), {str(reels[n].id) for n in ('a2', 'a3', 'a4')})
        self.assertTrue(all(reasons == ['top'] for reasons in flagged.values()))
        self.assertNotIn(str(weaker.id), flagged)

    @patch('api.notifications.send_push')
    def test_review_records_the_ruling_and_clears_the_flag(self, send_push):
        reel = _reel(self.challenge, self.athletes[0], claimed=12, detected=8)
        resp = self.client.post(reverse('reel-review', args=[reel.id]),
                                {'verified_reps': 10, 'review_note': 'two were short'})
        self.assertEqual(resp.status_code, 200, resp.data)
        self.assertEqual(resp.data['verified_reps'], 10)
        reel.refresh_from_db()
        self.assertEqual(reel.reviewed_by, self.coach)
        self.assertIsNotNone(reel.reviewed_at)

        queue = self._queue()
        self.assertEqual(queue['flagged_count'], 0)
        self.assertEqual(queue['reviewed_count'], 1)
        everything = self._queue('all')['results']
        self.assertFalse(everything[0]['needs_review'])

        send_push.assert_called_once()
        self.assertEqual(send_push.call_args.kwargs['user'], self.athletes[0])
        self.assertIn('counted 10', send_push.call_args.kwargs['body'])

    def test_ruling_changes_the_top_ranking(self):
        cheat = _reel(self.challenge, self.athletes[0], claimed=100, detected=100)
        self.client.post(reverse('reel-review', args=[cheat.id]), {'verified_reps': 0})
        for i, a in enumerate(self.athletes[1:4]):
            _reel(self.challenge, a, claimed=10 + i, detected=10 + i)
        from api.views.review_views import top_attempt_ids
        self.assertNotIn(cheat.id, top_attempt_ids(self.challenge))

    def test_review_rejects_bad_counts(self):
        reel = _reel(self.challenge, self.athletes[0], claimed=5, detected=3)
        for bad in ({}, {'verified_reps': -1}, {'verified_reps': 'ten'}):
            resp = self.client.post(reverse('reel-review', args=[reel.id]), bad)
            self.assertEqual(resp.status_code, 400, bad)

    def test_bad_show_value(self):
        resp = self.client.get(reverse('challenge-review-queue', args=[self.challenge.id]),
                               {'show': 'everything'})
        self.assertEqual(resp.status_code, 400)

    @patch('api.notifications.send_push')
    def test_coach_is_told_about_a_mismatch_when_it_posts(self, send_push):
        from api.notifications import notify_reel_posted
        notify_reel_posted(_reel(self.challenge, self.athletes[0], claimed=12, detected=8))
        coach_pushes = [c for c in send_push.call_args_list if c.kwargs['user'] == self.coach]
        self.assertEqual(len(coach_pushes), 1)
        self.assertEqual(coach_pushes[0].kwargs['data']['type'], 'reel_needs_review')

    @patch('api.notifications.send_push')
    def test_coach_is_not_told_when_counts_agree(self, send_push):
        from api.notifications import notify_reel_posted
        notify_reel_posted(_reel(self.challenge, self.athletes[0], claimed=8, detected=8))
        self.assertFalse([c for c in send_push.call_args_list if c.kwargs['user'] == self.coach])


class DemoVideoTest(APITestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.media)
        self.override.enable()
        self.coach = User.objects.create_user('coach', password='x')
        self.athlete = User.objects.create_user('athlete', password='x')
        self.challenge = _challenge(self.coach)
        ChallengeParticipant.objects.create(user=self.athlete, challenge=self.challenge)
        self.url = reverse('challenge-demo', args=[self.challenge.id, 'Pushups'])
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

    def test_one_demo_per_movement_replaces_the_old_one(self):
        self.client.put(self.url, {'video_file': self._video()}, format='multipart')
        old = ChallengeDemo.objects.get().video_file.path
        self.client.put(self.url, {'video_url': 'https://youtu.be/abc'}, format='json')
        self.assertEqual(ChallengeDemo.objects.count(), 1)
        import os
        self.assertFalse(os.path.exists(old))

    def test_athlete_sees_demo_on_the_challenge(self):
        self.client.put(self.url, {'video_url': 'https://youtu.be/abc'}, format='json')
        _auth(self.client, self.athlete)
        detail = self.client.get(reverse('challenge-detail', args=[self.challenge.id])).data
        self.assertEqual(detail['demos'][0]['movement'], 'Pushups')
        self.assertEqual(detail['demos'][0]['video_url'], 'https://youtu.be/abc')

    def test_needs_exactly_one_source(self):
        resp = self.client.put(self.url, {}, format='json')
        self.assertEqual(resp.status_code, 400)
        resp = self.client.put(self.url, {'video_file': self._video(),
                                          'video_url': 'https://youtu.be/abc'}, format='multipart')
        self.assertEqual(resp.status_code, 400)

    def test_rejects_non_web_links_and_non_video_files(self):
        resp = self.client.put(self.url, {'video_url': 'javascript:alert(1)'}, format='json')
        self.assertEqual(resp.status_code, 400)
        resp = self.client.put(self.url, {'video_file': self._video('x.exe')}, format='multipart')
        self.assertEqual(resp.status_code, 400)

    def test_movement_must_be_in_the_challenge(self):
        url = reverse('challenge-demo', args=[self.challenge.id, 'Squats'])
        resp = self.client.put(url, {'video_url': 'https://youtu.be/abc'}, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_coach_removes_the_demo(self):
        self.client.put(self.url, {'video_file': self._video()}, format='multipart')
        resp = self.client.delete(self.url)
        self.assertEqual(resp.status_code, 204)
        self.assertFalse(ChallengeDemo.objects.exists())
