# api/views/gym_views.py
#
# The gym is the social boundary: gym feed shows every Victory Reel from all
# of that gym's challenges to every gym member — lurkers included (that's the
# conversion funnel into joining a challenge). No billing in MVP.

from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.models.challenge import Challenge, VictoryReel
from api.models.gym import Gym, GymMembership
from api.serializers.challenge_serializers import (
    ChallengeSerializer,
    VictoryReelSerializer,
)
from api.serializers.gym_serializers import GymSerializer


def _require_membership(user, gym_id):
    if not GymMembership.objects.filter(gym_id=gym_id, user=user).exists():
        raise PermissionDenied('Join this gym to see its content.')


class GymCreateView(generics.CreateAPIView):
    """POST /api/gyms/create/ — create a gym; creator becomes owner + member."""
    serializer_class = GymSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        gym = serializer.save(owner=self.request.user)
        GymMembership.objects.get_or_create(gym=gym, user=self.request.user)


class JoinGymView(APIView):
    """POST /api/gyms/join/ {"invite_code": "..."} — join a gym by code."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        code = (request.data.get('invite_code') or '').strip().upper()
        if not code:
            return Response(
                {'invite_code': 'This field is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        gym = get_object_or_404(Gym, invite_code=code)
        _, created = GymMembership.objects.get_or_create(gym=gym, user=request.user)
        serializer = GymSerializer(gym, context={'request': request})
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class MyGymsView(generics.ListAPIView):
    """GET /api/gyms/my/ — gyms the user belongs to."""
    serializer_class = GymSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Gym.objects.filter(memberships__user=self.request.user)


class GymVictoryReelsView(generics.ListAPIView):
    """GET /api/gyms/<gym_id>/victory-reels/ — the gym feed.

    Every reel from every challenge at this gym, newest first. Members only.
    Never locked: lurkers watching is the point.
    """
    serializer_class = VictoryReelSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        gym_id = self.kwargs['gym_id']
        _require_membership(self.request.user, gym_id)
        return (
            VictoryReel.objects.filter(challenge__gym_id=gym_id)
            .select_related('user', 'challenge')
            .order_by('-created_at')
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['locked'] = False
        return context


class GymMembersView(APIView):
    """GET /api/gyms/<gym_id>/members/ — gym-mates (excluding the requester),
    used to pick people to invite when creating a challenge. Members only."""
    permission_classes = [IsAuthenticated]

    def get(self, request, gym_id):
        _require_membership(request.user, gym_id)
        memberships = (
            GymMembership.objects.filter(gym_id=gym_id)
            .exclude(user=request.user)
            .select_related('user')
            .order_by('user__username')
        )
        return Response([
            {'id': m.user.id, 'username': m.user.username}
            for m in memberships
        ])


class GymChallengesView(generics.ListAPIView):
    """GET /api/gyms/<gym_id>/challenges/ — all challenges at this gym, so
    members can browse and join. Members only."""
    serializer_class = ChallengeSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        gym_id = self.kwargs['gym_id']
        _require_membership(self.request.user, gym_id)
        return Challenge.objects.filter(gym_id=gym_id).order_by('-created_at')
