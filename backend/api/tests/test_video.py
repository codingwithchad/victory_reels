from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from django.core.files.uploadedfile import SimpleUploadedFile
from api.models.video import ChallengeVideo
from unittest import mock
from api.models.challenge import Challenge, ChallengeParticipant
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.tokens import RefreshToken
import tempfile
from datetime import date, time

class ChallengeVideoUploadTest(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='testuser', password='testpass')
        refresh = RefreshToken.for_user(self.user)
        self.access_token = str(refresh.access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.access_token}')
        
        self.challenge = Challenge.objects.create(
            title='Test Challenge',
            description='A test challenge',
            challenge_type='Pushups',
            reps_required=100,
            daily_reps_required=30,
            scoring_type='Unbroken Streak',
            start_date=date.today(),
            end_date=date.today(),
            start_time=time(6, 0),
            end_time=time(18, 0),
            duration=30,
            difficulty='Intermediate',
            max_participants=50,
            created_by=self.user
        )
        ChallengeParticipant.objects.create(user=self.user, challenge=self.challenge)
        self.url = reverse('challenge-video-upload', args=[self.challenge.id])

    @mock.patch('api.views.video_upload_views.process_video')
    def test_upload_video(self, _process_video):
        with tempfile.NamedTemporaryFile(suffix='.mp4') as temp_video:
            temp_video.write(b'\x00\x00\x00\x18ftypmp42')  # Writing minimal MP4 header
            temp_video.seek(0)
            video_file = SimpleUploadedFile(temp_video.name, temp_video.read(), content_type='video/mp4')
            response = self.client.post(
                self.url,
                {'video_file': video_file, 'challenge': self.challenge.id},
                format='multipart'
            )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(ChallengeVideo.objects.filter(challenge=self.challenge, user=self.user).exists())


    @mock.patch('api.views.video_upload_views.process_video')
    def test_non_participant_cannot_upload(self, process_video):
        outsider = get_user_model().objects.create_user(username='outsider', password='x')
        token = str(RefreshToken.for_user(outsider).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        video_file = SimpleUploadedFile('a.mp4', b'\x00\x00\x00\x18ftypmp42', content_type='video/mp4')
        response = self.client.post(self.url, {'video_file': video_file}, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        process_video.delay.assert_not_called()
