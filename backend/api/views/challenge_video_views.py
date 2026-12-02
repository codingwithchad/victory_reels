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
    reels_locked_for,
    user_can_view_challenge_content,
)
from django.db import models


# Utility Function: Get user's friends
def get_user_friends(user):
    friendships = Friendship.objects.filter(models.Q(user1=user) | models.Q(user2=user))
    return [f.user2 if f.user1 == user else f.user1 for f in friendships]


class ChallengeVideoListView(generics.ListAPIView):
    """
    API endpoint to retrieve all videos for a given challenge,
    sorted by the latest uploads.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = ChallengeVideoSerializer

    def get_queryset(self):
        challenge_id = self.kwargs.get('challenge_id')
        challenge = get_object_or_404(Challenge, id=challenge_id)
        # Visibility rule: same challenge OR same gym.
        if not user_can_view_challenge_content(self.request.user, challenge):
            raise PermissionDenied('Join the challenge or its gym to see these videos.')
        return ChallengeVideo.objects.filter(challenge_id=challenge_id).order_by('-created_at')


class VictoryReelView(generics.ListCreateAPIView):
    serializer_class = VictoryReelSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        challenge_id = self.kwargs['challenge_id']
        return VictoryReel.objects.filter(challenge_id=challenge_id).order_by('-created_at')

    def list(self, request, *args, **kwargs):
        challenge = get_object_or_404(Challenge, id=self.kwargs['challenge_id'])
        # Visibility rule: same challenge OR same gym.
        if not user_can_view_challenge_content(request.user, challenge):
            raise PermissionDenied('Join the challenge or its gym to see these reels.')

        queryset = self.get_queryset()
        # Post-to-unlock applies to competitors; gym-member lurkers who never
        # joined the challenge see everything (that's the conversion funnel).
        locked = reels_locked_for(request.user, challenge)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(
                page, many=True,
                context={'request': request, 'locked': locked},
            )
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(
            queryset, many=True,
            context={'request': request, 'locked': locked},
        )
        return Response(serializer.data)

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
