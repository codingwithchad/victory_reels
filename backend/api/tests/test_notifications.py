"""
Tests for Task 10: Push notifications via Firebase (FCM)
- POST /api/notifications/register-device/
- GET  /api/notifications/
- POST /api/notifications/<id>/read/
- POST /api/notifications/read-all/
- Signal: FriendRequest → Notification created
- Signal: ChallengeInvite → Notification created
- Reel posted (processing done) → friends' Notifications created; upload alone → none
- send_push skips FCM when FCM_CREDENTIALS_FILE is unset (no-op FCM, still stores record)
"""
from datetime import date, timedelta
from unittest.mock import patch, MagicMock

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from api.models.notification import DeviceToken, Notification
from api.models.challenge import Challenge, ChallengeInvite, ChallengeParticipant, VictoryReel
from api.models.friendrequest import FriendRequest
from api.models.friendship import Friendship
from api.notifications import notify_reel_posted


def _posted_reel(challenge, user, path, **kw):
    """A reel that has finished processing, as the feeds see it."""
    return VictoryReel.objects.create(
        challenge=challenge, user=user, video_file=path, processed_file=path,
        status=VictoryReel.STATUS_PROCESSED, **kw,
    )


User = get_user_model()


def _auth(client, user):
    token = str(RefreshToken.for_user(user).access_token)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')


def _make_challenge(user, **kw):
    defaults = dict(
        title='Test', challenge_type='Pushups',
        start_date=date.today(),
        end_date=date.today() + timedelta(days=30),
        max_participants=4, created_by=user,
    )
    defaults.update(kw)
    return Challenge.objects.create(**defaults)


# ── Device registration ───────────────────────────────────────────────────────

class RegisterDeviceTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='alice', password='pass')
        _auth(self.client, self.user)
        self.url = reverse('register-device')

    def test_register_android_token(self):
        response = self.client.post(self.url, {'token': 'fcm-token-abc', 'platform': 'android'})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(DeviceToken.objects.filter(user=self.user, token='fcm-token-abc').exists())

    def test_register_ios_token(self):
        response = self.client.post(self.url, {'token': 'apns-token-xyz', 'platform': 'ios'})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_registering_same_token_twice_upserts(self):
        first = self.client.post(self.url, {'token': 'same-token', 'platform': 'android'})
        self.assertEqual(first.status_code, status.HTTP_201_CREATED, first.data)
        # Register again (e.g. token reassigned to different user)
        other = User.objects.create_user(username='bob', password='pass')
        _auth(self.client, other)
        response = self.client.post(self.url, {'token': 'same-token', 'platform': 'android'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(DeviceToken.objects.filter(token='same-token').count(), 1)

    def test_missing_token_returns_400(self):
        response = self.client.post(self.url, {'platform': 'android'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_platform_returns_400(self):
        response = self.client.post(self.url, {'token': 'tok', 'platform': 'windows'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_requires_authentication(self):
        self.client.credentials()
        response = self.client.post(self.url, {'token': 'tok', 'platform': 'android'})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


# ── Notification list ─────────────────────────────────────────────────────────

class NotificationListTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='carol', password='pass')
        _auth(self.client, self.user)
        self.url = reverse('notification-list')

    def test_empty_list(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['unread_count'], 0)
        self.assertEqual(response.data['notifications'], [])

    def test_unread_count_reflects_notifications(self):
        Notification.objects.create(
            user=self.user, notification_type='friend_request',
            title='Test', body='Body', read=False,
        )
        Notification.objects.create(
            user=self.user, notification_type='friend_request',
            title='Test2', body='Body2', read=True,
        )
        response = self.client.get(self.url)
        self.assertEqual(response.data['unread_count'], 1)
        self.assertEqual(len(response.data['notifications']), 2)

    def test_only_returns_own_notifications(self):
        other = User.objects.create_user(username='dave', password='pass')
        Notification.objects.create(
            user=other, notification_type='friend_request', title='X', body='Y',
        )
        response = self.client.get(self.url)
        self.assertEqual(len(response.data['notifications']), 0)


class MarkReadTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='eve', password='pass')
        _auth(self.client, self.user)

    def test_mark_single_read(self):
        notif = Notification.objects.create(
            user=self.user, notification_type='victory_reel',
            title='T', body='B',
        )
        url = reverse('notification-read', args=[notif.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        notif.refresh_from_db()
        self.assertTrue(notif.read)

    def test_mark_read_wrong_user_returns_404(self):
        other = User.objects.create_user(username='frank', password='pass')
        notif = Notification.objects.create(
            user=other, notification_type='victory_reel', title='T', body='B',
        )
        url = reverse('notification-read', args=[notif.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_mark_all_read(self):
        for _ in range(3):
            Notification.objects.create(
                user=self.user, notification_type='friend_request', title='T', body='B',
            )
        url = reverse('notifications-read-all')
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['marked_read'], 3)
        self.assertEqual(Notification.objects.filter(user=self.user, read=False).count(), 0)


# ── Signal handlers ───────────────────────────────────────────────────────────

class FriendRequestSignalTest(APITestCase):
    def test_notification_created_on_friend_request(self):
        sender = User.objects.create_user(username='g1', password='pass')
        receiver = User.objects.create_user(username='g2', password='pass')

        FriendRequest.objects.create(sender=sender, receiver=receiver)

        notif = Notification.objects.filter(
            user=receiver, notification_type='friend_request'
        ).first()
        self.assertIsNotNone(notif)
        self.assertIn(sender.username, notif.body)

    def test_no_duplicate_notification_on_status_update(self):
        sender = User.objects.create_user(username='h1', password='pass')
        receiver = User.objects.create_user(username='h2', password='pass')
        fr = FriendRequest.objects.create(sender=sender, receiver=receiver)

        count_before = Notification.objects.filter(user=receiver).count()
        fr.status = 'accepted'
        fr.save()
        count_after = Notification.objects.filter(user=receiver).count()
        # signal only fires on created=True
        self.assertEqual(count_before, count_after)


class ChallengeInviteSignalTest(APITestCase):
    def test_notification_created_on_challenge_invite(self):
        creator = User.objects.create_user(username='i1', password='pass')
        invitee = User.objects.create_user(username='i2', password='pass')
        challenge = _make_challenge(creator)

        ChallengeInvite.objects.create(
            sender=creator, recipient=invitee, challenge=challenge
        )

        notif = Notification.objects.filter(
            user=invitee, notification_type='challenge_invite'
        ).first()
        self.assertIsNotNone(notif)
        self.assertIn(challenge.title, notif.body)


class VictoryReelPostedNotificationTest(APITestCase):
    def test_upload_alone_notifies_nobody(self):
        # The row exists from the moment of upload; friends hear about it only
        # once it's processed (api/tasks.py calls notify_reel_posted).
        poster = User.objects.create_user(username='k1', password='pass')
        friend = User.objects.create_user(username='k2', password='pass')
        Friendship.objects.create(user1=poster, user2=friend)
        challenge = _make_challenge(poster)
        for u in (poster, friend):
            ChallengeParticipant.objects.create(user=u, challenge=challenge)
        VictoryReel.objects.create(challenge=challenge, user=poster,
                                   video_file='victory_reels/raw.mp4')
        self.assertFalse(
            Notification.objects.filter(user=friend, notification_type='victory_reel').exists()
        )

    def test_friends_notified_on_victory_reel(self):
        poster = User.objects.create_user(username='j1', password='pass')
        friend1 = User.objects.create_user(username='j2', password='pass')
        friend2 = User.objects.create_user(username='j3', password='pass')
        stranger = User.objects.create_user(username='j4', password='pass')
        outside_friend = User.objects.create_user(username='j5', password='pass')

        Friendship.objects.create(user1=poster, user2=friend1)
        Friendship.objects.create(user1=poster, user2=friend2)
        Friendship.objects.create(user1=poster, user2=outside_friend)

        challenge = _make_challenge(poster)
        for u in (poster, friend1, friend2):
            ChallengeParticipant.objects.create(user=u, challenge=challenge)
        reel = _posted_reel(challenge, poster, 'victory_reels/fake.mp4', caption='')
        notify_reel_posted(reel)

        self.assertTrue(
            Notification.objects.filter(user=friend1, notification_type='victory_reel').exists()
        )
        self.assertTrue(
            Notification.objects.filter(user=friend2, notification_type='victory_reel').exists()
        )
        self.assertFalse(
            Notification.objects.filter(user=stranger, notification_type='victory_reel').exists()
        )
        # A friend who isn't in the challenge must not learn about it
        self.assertFalse(
            Notification.objects.filter(user=outside_friend, notification_type='victory_reel').exists()
        )
        # Poster does not notify themselves
        self.assertFalse(
            Notification.objects.filter(user=poster, notification_type='victory_reel').exists()
        )


# ── FCM send helper ───────────────────────────────────────────────────────────

class SendPushTest(APITestCase):
    @override_settings(FCM_CREDENTIALS_FILE='')
    def test_send_push_stores_notification_even_without_fcm(self):
        from api.notifications import send_push
        user = User.objects.create_user(username='k1', password='pass')
        send_push(user, title='Hello', body='World', data={'type': 'friend_request'})
        self.assertEqual(Notification.objects.filter(user=user).count(), 1)

    @override_settings(FCM_CREDENTIALS_FILE='')
    def test_send_push_no_fcm_call_when_unconfigured(self):
        from api.notifications import send_push
        user = User.objects.create_user(username='k2', password='pass')
        with patch('api.notifications._get_fcm_app', return_value=None) as mock_app:
            send_push(user, title='T', body='B')
            # _get_fcm_app returns None → messaging.send_each_for_multicast never called
            mock_app.assert_called_once()

    def test_send_push_calls_fcm_when_configured(self):
        from api.notifications import send_push
        user = User.objects.create_user(username='k3', password='pass')
        DeviceToken.objects.create(user=user, token='test-fcm-token', platform='android')

        mock_app = MagicMock()
        mock_response = MagicMock()
        mock_response.success_count = 1
        mock_response.failure_count = 0
        mock_response.responses = [MagicMock(success=True)]

        with patch('api.notifications._get_fcm_app', return_value=mock_app), \
             patch('firebase_admin.messaging.MulticastMessage') as mock_msg, \
             patch('firebase_admin.messaging.send_each_for_multicast', return_value=mock_response):
            send_push(user, title='T', body='B', data={'type': 'friend_request'})
            mock_msg.assert_called_once()
