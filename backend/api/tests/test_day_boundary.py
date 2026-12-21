"""The app's day follows settings.TIME_ZONE, not UTC.

"Post today to unlock" has to mean today where the members live. With the day
on UTC, an evening workout on the US east coast lands on tomorrow's date and
the unlock disappears at 7pm.
"""
from datetime import datetime, timezone as dt_timezone
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from api.models.challenge import ChallengeParticipant, VictoryReel
from api.tests.test_privacy_regressions import _challenge, _posted_reel
from api.views.visibility import has_posted_today

User = get_user_model()


def _utc(*args):
    return datetime(*args, tzinfo=dt_timezone.utc)


@override_settings(TIME_ZONE='America/New_York')
class DayBoundaryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('evening', password='x')
        self.challenge = _challenge(self.user)
        ChallengeParticipant.objects.create(user=self.user, challenge=self.challenge)

    def _post_at(self, when):
        reel = _posted_reel(self.challenge, self.user, 'victory_reels/e.mp4')
        VictoryReel.objects.filter(pk=reel.pk).update(created_at=when)

    def _posted_today_at(self, now):
        with mock.patch('django.utils.timezone.now', return_value=now):
            return has_posted_today(self.user, self.challenge.id)

    def test_evening_post_counts_for_the_same_local_day(self):
        # 8pm on Jan 5 in New York is already Jan 6 in UTC.
        self._post_at(_utc(2027, 1, 6, 1, 0))
        self.assertTrue(self._posted_today_at(_utc(2027, 1, 6, 3, 0)))   # 10pm Jan 5

    def test_unlock_ends_at_local_midnight(self):
        self._post_at(_utc(2027, 1, 6, 1, 0))                             # 8pm Jan 5
        self.assertFalse(self._posted_today_at(_utc(2027, 1, 6, 6, 0)))  # 1am Jan 6

    def test_morning_post_still_counts_in_the_evening(self):
        self._post_at(_utc(2027, 1, 5, 12, 0))                            # 7am Jan 5
        self.assertTrue(self._posted_today_at(_utc(2027, 1, 6, 4, 30)))  # 11:30pm Jan 5
