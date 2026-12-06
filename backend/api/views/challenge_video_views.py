from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied

from api.models.challenge import Challenge, VictoryReel
from api.serializers.challenge_serializers import VictoryReelSerializer
from api.serializers.video_serializer import VictoryReelUploadSerializer
from api.views.visibility import (
    user_can_view_challenge_content,
    viewable_reels_q,
)


class MyChallengeUploadsView(generics.ListAPIView):
    """
    The requester's own attempts for a challenge, in every state (raw file
    and processing status), newest first. Other people's attempts are only
    ever served as posted Victory Reels, where post-to-unlock applies.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = VictoryReelUploadSerializer

    def get_queryset(self):
        challenge_id = self.kwargs.get('challenge_id')
        challenge = get_object_or_404(Challenge, id=challenge_id)
        if not user_can_view_challenge_content(self.request.user, challenge):
            raise PermissionDenied('Join the challenge to see these videos.')
        return VictoryReel.objects.filter(
            challenge_id=challenge_id, user=self.request.user
        ).order_by('-created_at')


class VictoryReelView(generics.ListAPIView):
    """The challenge feed. Read-only: a reel is created by uploading an
    attempt (VictoryReelUploadView) and appears here once it's processed."""
    serializer_class = VictoryReelSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Participants get every posted reel (locked until they post today);
        # other gym members get only reels shared with the gym. See visibility.py.
        return (
            VictoryReel.objects.filter(challenge_id=self.kwargs['challenge_id'])
            .filter(viewable_reels_q(self.request.user))
            .distinct()
            .select_related('user', 'challenge')
            .order_by('-created_at')
        )

    def list(self, request, *args, **kwargs):
        challenge = get_object_or_404(Challenge, id=self.kwargs['challenge_id'])
        if not user_can_view_challenge_content(request.user, challenge):
            raise PermissionDenied('Join the challenge to see these reels.')

        queryset = self.get_queryset()
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        return Response(self.get_serializer(queryset, many=True).data)
