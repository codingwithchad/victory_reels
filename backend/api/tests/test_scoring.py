"""Scores and the leaderboard (api/scoring.py).

One number per attempt: reps for pushups and squats, seconds for plank. The
coach's ruling beats the athlete's count, which beats the auto count. The
leaderboard ranks each athlete's best attempt, and is locked like the reels
until the viewer has posted today.
"""
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from unittest import mock

from api.models.challenge import Challenge, ChallengeParticipant
from api.tests.test_coach import GymSetup
from api.tests.test_privacy_regressions import _auth, _posted_reel


class LeaderboardTest(GymSetup):
    def setUp(self):
        super().setUp()
        self.challenge_ = self.challenge(coaches=[self.coach])
        for a in self.athletes:
            ChallengeParticipant.objects.create(user=a, challenge=self.challenge_)

    def post(self, athlete, challenge=None, **counts):
        return _posted_reel(challenge or self.challenge_, athlete,
                            f'victory_reels/{athlete.username}.mp4', **counts)

    def board(self, viewer, challenge=None):
        _auth(self.client, viewer)
        resp = self.client.get(reverse(
            'challenge-leaderboard', args=[(challenge or self.challenge_).id]))
        self.assertEqual(resp.status_code, 200)
        return resp.data

    def test_ranks_each_athletes_best_attempt(self):
        a0, a1, a2, a3 = self.athletes
        self.post(a0, claimed_reps=20)
        self.post(a0, claimed_reps=31)          # a0's best
        self.post(a1, claimed_reps=40)
        self.post(a2, detected_reps=12)         # no claim: the auto count stands
        rows = self.board(self.coach)
        self.assertEqual(
            [(r['username'], r['rank'], r['best'], r['attempts'], r['score']) for r in rows],
            [('a1', 1, 40, 1, '40 reps'), ('a0', 2, 31, 2, '31 reps'),
             ('a2', 3, 12, 1, '12 reps'), ('a3', None, None, 0, None)],
        )

    def test_the_coachs_ruling_stands_over_the_claim(self):
        a0, a1 = self.athletes[:2]
        self.post(a0, claimed_reps=50, detected_reps=30, verified_reps=28)
        self.post(a1, claimed_reps=29)
        rows = self.board(self.coach)
        self.assertEqual([(r['username'], r['best']) for r in rows[:2]], [('a1', 29), ('a0', 28)])

    def test_equal_bests_share_a_rank(self):
        a0, a1, a2 = self.athletes[:3]
        self.post(a0, claimed_reps=30)
        self.post(a1, claimed_reps=30)
        self.post(a2, claimed_reps=10)
        self.assertEqual([r['rank'] for r in self.board(self.coach)], [1, 1, 3, None])

    def test_plank_scores_in_seconds(self):
        plank = self.challenge(coaches=[self.coach], challenge_type='Plank', attempt_seconds=120)
        ChallengeParticipant.objects.create(user=self.athletes[0], challenge=plank)
        self.post(self.athletes[0], challenge=plank, claimed_reps=95)
        row = self.board(self.coach, plank)[0]
        self.assertEqual((row['best'], row['unit'], row['score']), (95, 'sec', '95 sec'))

    def test_locked_until_the_viewer_posts_today(self):
        a0, a1 = self.athletes[:2]
        self.post(a0, claimed_reps=40)
        rows = self.board(a1)
        self.assertTrue(all(r['locked'] for r in rows))
        for r in rows:
            self.assertIsNone(r['best'])
            self.assertIsNone(r['score'])
            self.assertIsNone(r['rank'])
            self.assertIsNone(r['attempts'])
        # Name order, so the order gives nothing away either.
        self.assertEqual([r['username'] for r in rows], ['a0', 'a1', 'a2', 'a3'])
        self.post(a1, claimed_reps=5)
        rows = self.board(a1)
        self.assertFalse(any(r['locked'] for r in rows))
        self.assertEqual(rows[0]['best'], 40)

    def test_query_count_does_not_grow_with_participants(self):
        for a in self.athletes:
            self.post(a, claimed_reps=10)
        _auth(self.client, self.coach)
        url = reverse('challenge-leaderboard', args=[self.challenge_.id])
        # The signed-in user, the challenge, two coach checks, participants, scores.
        with self.assertNumQueries(6):
            self.client.get(url)


class FirstThreeChallengeTypesTest(GymSetup):
    def test_coach_creates_pushups_squats_and_plank(self):
        for kind in ('Pushups', 'Squats', 'Plank'):
            resp = self.create(self.coach, challenge_type=kind, attempt_seconds=60,
                               title=f'{kind} challenge')
            self.assertEqual(resp.status_code, 201, resp.data)
            self.assertEqual(resp.data['challenge_type'], kind)
        self.assertEqual(Challenge.objects.count(), 3)

    def _upload(self, challenge, **fields):
        athlete = self.athletes[0]
        ChallengeParticipant.objects.get_or_create(user=athlete, challenge=challenge)
        _auth(self.client, athlete)
        video = SimpleUploadedFile('a.mp4', b'x', content_type='video/mp4')
        with mock.patch('api.views.video_upload_views.process_video.delay'):
            return self.client.post(
                reverse('challenge-video-upload', args=[challenge.id]),
                {'video_file': video, **fields}, format='multipart')

    def test_manual_count_alone_is_accepted(self):
        resp = self._upload(self.challenge(), claimed_reps=17)
        self.assertEqual(resp.status_code, 201, resp.data)
        self.assertEqual((resp.data['claimed_reps'], resp.data['detected_reps']), (17, None))

    def test_auto_count_and_manual_count_are_both_kept(self):
        resp = self._upload(self.challenge(challenge_type='Squats'),
                            claimed_reps=17, detected_reps=15)
        self.assertEqual((resp.data['claimed_reps'], resp.data['detected_reps']), (17, 15))

    def test_plank_hold_cannot_be_longer_than_the_recording(self):
        plank = self.challenge(challenge_type='Plank', attempt_seconds=60)
        self.assertEqual(self._upload(plank, claimed_reps=61).status_code, 400)
        self.assertEqual(self._upload(plank, claimed_reps=60).status_code, 201)


class UnhandledErrorTest(GymSetup):
    """A bug in a view comes back as JSON with an id that is also in the log."""

    @override_settings(DEBUG=False)
    def test_error_id_in_response_and_log(self):
        self.client.raise_request_exception = False
        _auth(self.client, self.coach)
        challenge = self.challenge(coaches=[self.coach])
        with mock.patch('api.scoring.leaderboard', side_effect=RuntimeError('boom')), \
                self.assertLogs('api.errors', level='ERROR') as logs:
            resp = self.client.get(reverse('challenge-leaderboard', args=[challenge.id]))
        self.assertEqual(resp.status_code, 500)
        error_id = resp.json()['error_id']
        self.assertEqual(len(error_id), 8)
        self.assertIn(error_id, logs.output[0])
        self.assertIn('boom', logs.output[0])
