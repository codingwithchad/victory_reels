from rest_framework import generics
from rest_framework.exceptions import PermissionDenied, ValidationError, NotFound
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db import models
from django.utils import timezone

from api.models.challenge import Challenge, ChallengeParticipant, ChallengeFeed, VictoryReel, Accomplishment
from api.serializers.challenge_serializers import (
    ChallengeSerializer,
    ChallengeDetailSerializer,
    ChallengeFeedSerializer,    
    AccomplishmentSerializer,
)
from api.models.friendship import Friendship
from api.views.visibility import (
    discoverable_challenges_q,
    is_challenge_coach,
    is_challenge_participant,
    user_can_discover_challenge,
    user_can_view_challenge_content,
)


# Utility Function: Get user's friends
def get_user_friends(user):
    friendships = Friendship.objects.filter(models.Q(user1=user) | models.Q(user2=user))
    return [f.user2 if f.user1 == user else f.user1 for f in friendships]


class ChallengeCreateView(generics.CreateAPIView):
    serializer_class = ChallengeSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        # The creator is the coach. They take part too unless they opt out
        # (a gym coach running it for members usually doesn't).
        join = serializer.validated_data.get('join_as_participant', True)
        challenge = serializer.save(created_by=self.request.user)
        if join:
            ChallengeParticipant.objects.create(user=self.request.user, challenge=challenge)


class ChallengeDetailView(generics.RetrieveAPIView):
    queryset = Challenge.objects.all()
    serializer_class = ChallengeDetailSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        challenge = super().get_object()
        if not (user_can_discover_challenge(self.request.user, challenge)
                or user_can_view_challenge_content(self.request.user, challenge)):
            # 404 rather than 403 so private gym challenges don't leak existence.
            raise NotFound("Challenge not found.")
        return challenge


class PublicChallengesView(generics.ListAPIView):
    serializer_class = ChallengeSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['challenge_type', 'difficulty']
    search_fields = ['title', 'description']
    ordering_fields = ['start_date', 'end_date', 'created_at']
    ordering = ['start_date']

    def get_queryset(self):
        today = timezone.now().date()
        status = self.request.query_params.get("status", "")
        # Gym challenges are only listed for that gym's members.
        visible = Challenge.objects.filter(
            discoverable_challenges_q(self.request.user)
        ).distinct()

        if status == "upcoming":
            return visible.filter(start_date__gt=today)
        elif status == "active":
            return visible.filter(start_date__lte=today, end_date__gte=today)
        elif status == "completed":
            return visible.filter(end_date__lt=today)
        return Challenge.objects.none()


class UserChallengesView(generics.ListAPIView):
    serializer_class = ChallengeSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Challenges you take part in, plus the ones you coach.
        user = self.request.user
        return (
            Challenge.objects.filter(
                models.Q(challengeparticipant__user=user) | models.Q(created_by=user)
            )
            .distinct()
            .order_by('id')
        )


class FriendsChallengesView(generics.ListAPIView):
    serializer_class = ChallengeSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        friends = get_user_friends(self.request.user)
        return Challenge.objects.filter(
            challengeparticipant__user__in=friends
        ).filter(discoverable_challenges_q(self.request.user)).distinct()


class ChallengeFeedView(generics.ListCreateAPIView):
    serializer_class = ChallengeFeedSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        challenge_id = self.kwargs['challenge_id']
        try:
            challenge = Challenge.objects.get(id=challenge_id)
        except Challenge.DoesNotExist:
            raise NotFound("Challenge not found.")
        # Feed posts have no share opt-in, so they stay participants-only
        # (and the coach's).
        if not (is_challenge_participant(self.request.user, challenge)
                or is_challenge_coach(self.request.user, challenge)):
            raise PermissionDenied("Join the challenge to see this feed.")
        return ChallengeFeed.objects.filter(challenge_id=challenge_id).order_by('created_at')

    def perform_create(self, serializer):
        try:
            challenge = Challenge.objects.get(id=self.kwargs['challenge_id'])
        except Challenge.DoesNotExist:
            raise NotFound("Challenge not found.")
        
        if not ChallengeParticipant.objects.filter(user=self.request.user, challenge=challenge).exists():
            raise ValidationError("You are not a participant in this challenge.")
        
        serializer.save(user=self.request.user, challenge=challenge)




class AccomplishmentView(generics.ListCreateAPIView):
    serializer_class = AccomplishmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        challenge_id = self.kwargs.get('challenge_id')
        return Accomplishment.objects.filter(challenge_id=challenge_id, user=self.request.user)

    def perform_create(self, serializer):
        try:
            challenge = Challenge.objects.get(id=self.kwargs.get('challenge_id'))
        except Challenge.DoesNotExist:
            raise ValidationError({"challenge": "Challenge not found."})

        if not ChallengeParticipant.objects.filter(user=self.request.user, challenge=challenge).exists():
            raise ValidationError({"challenge": "You are not a participant in this challenge."})

        serializer.save(user=self.request.user, challenge=challenge)


class ChallengeLeaderboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, challenge_id):
        challenge = Challenge.objects.filter(id=challenge_id).first()
        if challenge is None or not user_can_view_challenge_content(request.user, challenge):
            raise NotFound("Challenge not found.")

        participants = ChallengeParticipant.objects.filter(
            challenge_id=challenge_id
        ).select_related('user')

        leaderboard = []
        for p in participants:
            # Score based on VictoryReels count (100 pts per reel)
            score = VictoryReel.objects.posted().filter(
                challenge_id=challenge_id, user=p.user
            ).count() * 100
            leaderboard.append({
                'user_id': str(p.user.id),
                'username': p.user.username,
                'score': f'{score} pts'
            })

        # Sort by score descending
        leaderboard.sort(key=lambda x: int(x['score'].split()[0]), reverse=True)
        return Response(leaderboard)
