# api/views/demo_views.py
#
# Coach demonstration videos: one per challenge per movement, recorded in the
# app, uploaded, or linked (e.g. a YouTube video). A demo is the coach's
# content, not an athlete's attempt, so anyone who can see the challenge can
# watch it (the same rule as the challenge's detail page). Only the coach can
# set or remove it.

from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.models.challenge import Challenge, ChallengeDemo
from api.serializers.challenge_serializers import ChallengeDemoSerializer
from api.serializers.video_serializer import ALLOWED_VIDEO_EXTENSIONS, MAX_VIDEO_SIZE_BYTES
from api.views.visibility import (
    is_challenge_coach,
    user_can_discover_challenge,
    user_can_view_challenge_content,
)


class DemoInputSerializer(serializers.Serializer):
    """Exactly one of a video file or an http(s) link."""
    video_file = serializers.FileField(required=False)
    video_url = serializers.URLField(required=False, allow_blank=True, max_length=500)

    def validate_video_file(self, value):
        if not value.name.lower().endswith(ALLOWED_VIDEO_EXTENSIONS):
            raise serializers.ValidationError(
                f'Unsupported file type. Allowed: {", ".join(ALLOWED_VIDEO_EXTENSIONS)}'
            )
        if value.size > MAX_VIDEO_SIZE_BYTES:
            raise serializers.ValidationError(
                f'Video file too large. Maximum size is {MAX_VIDEO_SIZE_BYTES // (1024 * 1024)} MB.'
            )
        return value

    def validate_video_url(self, value):
        if value and not value.lower().startswith(('http://', 'https://')):
            raise serializers.ValidationError('The link must start with http:// or https://.')
        return value

    def validate(self, data):
        has_file = bool(data.get('video_file'))
        has_url = bool(data.get('video_url'))
        if has_file == has_url:
            raise serializers.ValidationError('Send either a video file or a link, not both.')
        return data


def _viewable_challenge_or_404(user, challenge_id):
    challenge = Challenge.objects.filter(id=challenge_id).first()
    if challenge is None or not (user_can_discover_challenge(user, challenge)
                                 or user_can_view_challenge_content(user, challenge)):
        raise NotFound('Challenge not found.')
    return challenge


class ChallengeDemoListView(APIView):
    """GET /api/challenges/<id>/demos/ — the challenge's demo videos."""
    permission_classes = [IsAuthenticated]

    def get(self, request, challenge_id):
        challenge = _viewable_challenge_or_404(request.user, challenge_id)
        demos = challenge.demos.order_by('movement')
        return Response(ChallengeDemoSerializer(
            demos, many=True, context={'request': request}).data)


class ChallengeDemoView(APIView):
    """PUT /api/challenges/<id>/demos/<movement>/ — the coach sets the demo
    (multipart `video_file`, or `video_url`); it replaces any earlier one.
    DELETE removes it."""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def _coached_challenge(self, request, challenge_id, movement):
        challenge = _viewable_challenge_or_404(request.user, challenge_id)
        if not is_challenge_coach(request.user, challenge):
            # The coach is the only one who can change it; others can see it
            # exists, so this is a plain 403.
            return challenge, Response(
                {'detail': 'Only the challenge coach can set its demo.'},
                status=status.HTTP_403_FORBIDDEN)
        if movement not in challenge.movements():
            return challenge, Response(
                {'detail': f'{movement} is not a movement in this challenge.'},
                status=status.HTTP_400_BAD_REQUEST)
        return challenge, None

    def put(self, request, challenge_id, movement):
        challenge, error = self._coached_challenge(request, challenge_id, movement)
        if error:
            return error
        data = DemoInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)

        demo = ChallengeDemo.objects.filter(challenge=challenge, movement=movement).first()
        if demo is None:
            demo = ChallengeDemo(challenge=challenge, movement=movement)
        old_file = demo.video_file.name if demo.video_file else None

        demo.created_by = request.user
        if data.validated_data.get('video_file'):
            demo.video_file = data.validated_data['video_file']
            demo.video_url = ''
        else:
            demo.video_file = None
            demo.video_url = data.validated_data['video_url']
        demo.save()

        if old_file and old_file != (demo.video_file.name if demo.video_file else None):
            demo.video_file.storage.delete(old_file)

        return Response(ChallengeDemoSerializer(demo, context={'request': request}).data,
                        status=status.HTTP_200_OK)

    def delete(self, request, challenge_id, movement):
        challenge, error = self._coached_challenge(request, challenge_id, movement)
        if error:
            return error
        demo = get_object_or_404(ChallengeDemo, challenge=challenge, movement=movement)
        if demo.video_file:
            demo.video_file.delete(save=False)
        demo.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
