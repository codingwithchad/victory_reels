from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError, NotFound

from api.models.video import ChallengeVideo
from api.serializers.video_serializer import ChallengeVideoSerializer
from api.serializers.challenge_serializers import VictoryReelSerializer, VictoryReel
from api.models.challenge import Challenge, ChallengeParticipant, VictoryReel
from api.models.friendship import Friendship
from api.views.visibility import (
    user_can_view_challenge_content,
    viewable_reels_q,
)
from django.db import models


# Utility Function: Get user's friends
def get_user_friends(user):
    friendships = Friendship.objects.filter(models.Q(user1=user) | models.Q(user2=user))
    return [f.user2 if f.user1 == user else f.user1 for f in friendships]


class ChallengeVideoListView(generics.ListAPIView):
    """
    The requester's own uploads for a challenge (raw files and processing
    state), newest first. Other people's attempts are only ever served as
    Victory Reels, where post-to-unlock applies.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = ChallengeVideoSerializer

    def get_queryset(self):
        challenge_id = self.kwargs.get('challenge_id')
        challenge = get_object_or_404(Challenge, id=challenge_id)
        if not user_can_view_challenge_content(self.request.user, challenge):
            raise PermissionDenied('Join the challenge to see these videos.')
        return ChallengeVideo.objects.filter(
            challenge_id=challenge_id, user=self.request.user
        ).order_by('-created_at')


class VictoryReelView(generics.ListCreateAPIView):
    serializer_class = VictoryReelSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Participants get every reel (locked until they post today); other
        # gym members get only reels shared with the gym. See visibility.py.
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

    def perform_create(self, serializer):
        challenge_id = self.kwargs.get('challenge_id')
        try:
            challenge = Challenge.objects.get(id=challenge_id)
        except Challenge.DoesNotExist:
            raise ValidationError({"challenge": "Challenge not found."})

        if not ChallengeParticipant.objects.filter(
            user=self.request.user, challenge=challenge
        ).exists():
            raise ValidationError({"challenge": "You are not a participant in this challenge."})

        serializer.save(user=self.request.user, challenge=challenge)
