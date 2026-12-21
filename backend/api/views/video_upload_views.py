import logging
from django.shortcuts import get_object_or_404
from rest_framework import status, generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework.exceptions import PermissionDenied, ValidationError

from api.models.challenge import Challenge, VictoryReel
from api.views.visibility import is_challenge_participant
from api.serializers.video_serializer import VictoryReelUploadSerializer
from api.tasks import process_video

logger = logging.getLogger(__name__)


class VictoryReelUploadView(generics.CreateAPIView):
    """Upload an attempt. It becomes a Victory Reel in the feed once the
    worker has transcoded it (status PROCESSED)."""
    serializer_class = VictoryReelUploadSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser]

    def perform_create(self, serializer):
        challenge_id = self.kwargs['challenge_id']
        challenge = get_object_or_404(Challenge, id=challenge_id)
        if not is_challenge_participant(self.request.user, challenge):
            raise PermissionDenied('Join the challenge before uploading an attempt.')
        # A plank hold can't be longer than the recording it was held in.
        claimed = serializer.validated_data.get('claimed_reps')
        if (challenge.challenge_type == Challenge.PLANK and claimed is not None
                and claimed > challenge.attempt_seconds):
            raise ValidationError({'claimed_reps': (
                f'A hold in this challenge is at most {challenge.attempt_seconds} seconds.')})
        self.video = serializer.save(user=self.request.user, challenge=challenge)
        self.video.status = VictoryReel.STATUS_PROCESSING
        self.video.save(update_fields=['status'])

        # Dispatch async — returns immediately
        process_video.delay(
            video_id=str(self.video.id),
            challenge_id=str(challenge_id),
            video_path=self.video.video_file.path,
            filename=self.video.video_file.name,
        )
        logger.info("Queued video processing for video %s", self.video.id)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        output = VictoryReelUploadSerializer(self.video, context={'request': request})
        return Response(output.data, status=status.HTTP_201_CREATED, headers=headers)


class VideoStatusView(APIView):
    """GET /api/challenges/videos/<video_id>/status/ — poll processing state."""
    permission_classes = [IsAuthenticated]

    def get(self, request, video_id):
        video = get_object_or_404(VictoryReel, pk=video_id, user=request.user)
        return Response({
            'video_id': str(video.id),
            'status': video.status,
            'processed_url': (
                request.build_absolute_uri(video.processed_file.url)
                if video.processed_file
                else None
            ),
        })
