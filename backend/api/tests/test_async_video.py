"""
Tests for Task 8: Async video processing with Celery
- Upload endpoint returns 201 immediately with status=PROCESSING
- GET /api/challenges/videos/<id>/status/ returns current status
- process_video task updates status to PROCESSED or FAILED
"""
import uuid
from datetime import date, timedelta
from unittest.mock import patch, MagicMock

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from api.models.challenge import Challenge, ChallengeParticipant
from api.models.challenge import VictoryReel

User = get_user_model()


def _make_challenge(user, **kwargs):
    defaults = dict(
        title='Test Challenge',
        challenge_type='Pushups',
        start_date=date.today(),
        end_date=date.today() + timedelta(days=30),
        max_participants=4,
        created_by=user,
    )
    defaults.update(kwargs)
    return Challenge.objects.create(**defaults)


def _auth_client(client, user):
    token = str(RefreshToken.for_user(user).access_token)
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')


class VideoUploadReturnsImmediatelyTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='uploader', password='pass')
        _auth_client(self.client, self.user)
        self.challenge = _make_challenge(self.user)
        ChallengeParticipant.objects.create(user=self.user, challenge=self.challenge)
        self.url = reverse('challenge-video-upload', args=[self.challenge.id])

    @patch('api.views.video_upload_views.process_video')
    def test_upload_returns_201_immediately(self, mock_task):
        """Upload should return 201 without waiting for processing."""
        mock_task.delay = MagicMock()
        video_content = ContentFile(b'fake video data', name='test.mp4')
        response = self.client.post(
            self.url,
            {'video_file': video_content, 'caption': 'Test'},
            format='multipart',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        # Task was queued, not run inline
        mock_task.delay.assert_called_once()

    @patch('api.views.video_upload_views.process_video')
    def test_upload_sets_status_processing(self, mock_task):
        mock_task.delay = MagicMock()
        video_content = ContentFile(b'fake video data', name='test.mp4')
        response = self.client.post(
            self.url,
            {'video_file': video_content, 'caption': ''},
            format='multipart',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], VictoryReel.STATUS_PROCESSING)

    @patch('api.views.video_upload_views.process_video')
    def test_upload_response_includes_video_id(self, mock_task):
        mock_task.delay = MagicMock()
        video_content = ContentFile(b'fake video data', name='test.mp4')
        response = self.client.post(
            self.url,
            {'video_file': video_content, 'caption': ''},
            format='multipart',
        )
        self.assertIn('id', response.data)


class VideoStatusViewTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='statususer', password='pass')
        _auth_client(self.client, self.user)
        self.challenge = _make_challenge(self.user)

    def _create_video(self, status_val=VictoryReel.STATUS_PROCESSING):
        video = VictoryReel(
            challenge=self.challenge,
            user=self.user,
            caption='test',
            status=status_val,
        )
        video.video_file.save('test.mp4', ContentFile(b'fake'), save=True)
        return video

    def test_status_returns_processing(self):
        video = self._create_video(VictoryReel.STATUS_PROCESSING)
        url = reverse('video-status', args=[video.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], VictoryReel.STATUS_PROCESSING)

    def test_status_returns_processed(self):
        video = self._create_video(VictoryReel.STATUS_PROCESSED)
        url = reverse('video-status', args=[video.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], VictoryReel.STATUS_PROCESSED)

    def test_status_returns_404_for_other_user(self):
        """Users can only poll their own videos."""
        other = User.objects.create_user(username='other', password='pass')
        _auth_client(self.client, other)
        video = self._create_video()
        url = reverse('video-status', args=[video.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_status_includes_video_id(self):
        video = self._create_video()
        url = reverse('video-status', args=[video.id])
        response = self.client.get(url)
        self.assertEqual(response.data['video_id'], str(video.id))


class ProcessVideoTaskTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='taskuser', password='pass')
        self.challenge = _make_challenge(self.user)
        self.video = VictoryReel(
            challenge=self.challenge,
            user=self.user,
            caption='',
            status=VictoryReel.STATUS_PROCESSING,
        )
        self.video.video_file.save('task_test.mp4', ContentFile(b'fake'), save=True)

    @patch('api.tasks.requests.post')
    def test_task_marks_processed_on_success(self, mock_post):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {'processed_path': 'processed_videos/out.mp4'}
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        from api.tasks import process_video
        process_video(
            str(self.video.id),
            str(self.challenge.id),
            self.video.video_file.path,
            self.video.video_file.name,
        )
        self.video.refresh_from_db()
        self.assertEqual(self.video.status, VictoryReel.STATUS_PROCESSED)

    @patch('api.notifications.notify_reel_posted')
    @patch('api.tasks.requests.post')
    def test_success_posts_the_same_row_and_notifies(self, mock_post, mock_notify):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {'processed_path': 'processed_videos/out.mp4'}
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        from api.tasks import process_video
        process_video(
            str(self.video.id),
            str(self.challenge.id),
            self.video.video_file.path,
            self.video.video_file.name,
        )
        # One attempt, one row: processing updates it rather than copying it.
        self.assertEqual(VictoryReel.objects.filter(user=self.user).count(), 1)
        self.assertEqual(VictoryReel.objects.posted().get().pk, self.video.pk)
        mock_notify.assert_called_once()
        self.assertEqual(mock_notify.call_args.args[0].pk, self.video.pk)

    @patch('api.notifications.notify_reel_posted')
    @patch('api.tasks.requests.post', side_effect=Exception('timeout'))
    def test_failure_notifies_nobody(self, _mock_post, mock_notify):
        from api.tasks import process_video
        with patch.object(process_video, 'retry', side_effect=process_video.MaxRetriesExceededError()):
            process_video(
                str(self.video.id),
                str(self.challenge.id),
                self.video.video_file.path,
                self.video.video_file.name,
            )
        mock_notify.assert_not_called()
        self.assertFalse(VictoryReel.objects.posted().exists())

    @patch('api.tasks.requests.post', side_effect=Exception('timeout'))
    def test_task_marks_failed_after_max_retries(self, _mock_post):
        from api.tasks import process_video
        # Call the underlying function directly (bypassing Celery retry machinery)
        # by patching self.retry to raise MaxRetriesExceededError
        with patch.object(process_video, 'retry', side_effect=process_video.MaxRetriesExceededError()):
            process_video(
                str(self.video.id),
                str(self.challenge.id),
                self.video.video_file.path,
                self.video.video_file.name,
            )
        self.video.refresh_from_db()
        self.assertEqual(self.video.status, VictoryReel.STATUS_FAILED)
