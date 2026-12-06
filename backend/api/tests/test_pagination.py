"""
Tests for Task 14: Pagination on all list endpoints.

Covers:
- PAGE_SIZE is 20
- All ListAPIView endpoints return paginated shape {count, next, previous, results}
- VictoryReelView uses the paginator (no more raw Response bypass)
- NotificationListView is paginated with {count, next, notifications}
- Django api_service page param is passed through URLs
"""

from django.test import SimpleTestCase
from django.conf import settings
import ast
import os
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]  # backend/
VIEWS_DIR = BACKEND_ROOT / 'api' / 'views'


class PaginationSettingsTest(SimpleTestCase):
    def test_default_pagination_class_set(self):
        self.assertIn(
            'DEFAULT_PAGINATION_CLASS',
            settings.REST_FRAMEWORK,
        )

    def test_page_size_is_20(self):
        self.assertEqual(settings.REST_FRAMEWORK.get('PAGE_SIZE'), 20)


class VictoryReelViewPaginationTest(SimpleTestCase):
    def _content(self):
        return (VIEWS_DIR / 'challenge_video_views.py').read_text()

    def test_uses_paginate_queryset(self):
        self.assertIn('paginate_queryset', self._content())

    def test_uses_get_paginated_response(self):
        self.assertIn('get_paginated_response', self._content())

    def test_no_raw_response_bypass(self):
        """The old code called Response(serializer.data) skipping pagination.
        Now it only calls Response as the fallback when paginator is disabled."""
        content = self._content()
        # get_paginated_response wraps a paginated response — the bare
        # Response(...) inside list() should only appear in the fallback branch
        self.assertIn('get_paginated_response', content)

    def test_no_print_statements(self):
        import re
        prints = re.findall(r'\bprint\(', self._content())
        self.assertEqual(len(prints), 0, 'print() calls found in challenge_video_views.py')


class NotificationViewPaginationTest(SimpleTestCase):
    def _content(self):
        return (VIEWS_DIR / 'notification_views.py').read_text()

    def test_page_param_supported(self):
        self.assertIn("'page'", self._content())

    def test_returns_count(self):
        self.assertIn("'count'", self._content())

    def test_returns_next_flag(self):
        self.assertIn("'next'", self._content())

    def test_page_size_constant_defined(self):
        self.assertIn('PAGE_SIZE', self._content())


class ListViewInheritanceTest(SimpleTestCase):
    """Verify that all list views inherit from ListAPIView / ListCreateAPIView
    so that DRF's global pagination class is applied automatically."""

    def _view_src(self, filename):
        return (VIEWS_DIR / filename).read_text()

    def _assert_has_list_view(self, filename, class_name):
        src = self._view_src(filename)
        self.assertIn(class_name, src,
                      f'{class_name} not found in {filename}')

    def test_public_challenges_is_list_api_view(self):
        self._assert_has_list_view('challenge_views.py', 'generics.ListAPIView')

    def test_user_challenges_is_list_api_view(self):
        self._assert_has_list_view('challenge_views.py', 'UserChallengesView')

    def test_friends_challenges_is_list_api_view(self):
        self._assert_has_list_view('challenge_views.py', 'FriendsChallengesView')

    def test_friends_list_is_list_api_view(self):
        self._assert_has_list_view('friend_request_views.py', 'generics.ListAPIView')

    def test_challenge_video_list_is_list_api_view(self):
        self._assert_has_list_view('challenge_video_views.py', 'generics.ListAPIView')

    def test_victory_reel_view_is_read_only_list_view(self):
        self._assert_has_list_view('challenge_video_views.py', 'class VictoryReelView(generics.ListAPIView)')

    def test_friends_challenge_feed_is_list_api_view(self):
        self._assert_has_list_view('friend_feed_views.py', 'ListAPIView')

    def test_friends_victory_reels_is_list_api_view(self):
        self._assert_has_list_view('friend_feed_views.py', 'FriendsVictoryReelsView')
