"""
Tests for Task 2 model changes:
- Friendship unique constraint prevents duplicate friendships
"""
from django.test import TestCase
from django.db import IntegrityError
from django.contrib.auth import get_user_model
from api.models.friendship import Friendship

User = get_user_model()


class FriendshipUniqueConstraintTest(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(username='alice', password='pass')
        self.user_b = User.objects.create_user(username='bob', password='pass')

    def test_friendship_created_successfully(self):
        friendship = Friendship.objects.create(user1=self.user_a, user2=self.user_b)
        self.assertIsNotNone(friendship.pk)

    def test_duplicate_friendship_raises_integrity_error(self):
        Friendship.objects.create(user1=self.user_a, user2=self.user_b)
        with self.assertRaises(IntegrityError):
            Friendship.objects.create(user1=self.user_a, user2=self.user_b)

    def test_reverse_friendship_is_allowed(self):
        """(A→B) and (B→A) are distinct rows — only exact duplicates are blocked."""
        Friendship.objects.create(user1=self.user_a, user2=self.user_b)
        # Should not raise
        Friendship.objects.create(user1=self.user_b, user2=self.user_a)
        self.assertEqual(Friendship.objects.filter(
            user1__in=[self.user_a, self.user_b],
            user2__in=[self.user_a, self.user_b],
        ).count(), 2)

    def test_friendship_with_different_users_allowed(self):
        user_c = User.objects.create_user(username='carol', password='pass')
        Friendship.objects.create(user1=self.user_a, user2=self.user_b)
        Friendship.objects.create(user1=self.user_a, user2=user_c)
        self.assertEqual(Friendship.objects.filter(user1=self.user_a).count(), 2)
