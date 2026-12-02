from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from api.models.challenge import ChallengeFeed, VictoryReel
from api.models import Friendship
from api.serializers.challenge_serializers import ChallengeFeedSerializer, VictoryReelSerializer
from django.db import models
from api.views.visibility import viewable_content_q


class FriendsChallengeFeedView(ListAPIView):
    """
    API view to list all feed posts by friends across all challenges.
    """
    serializer_class = ChallengeFeedSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        friendships = Friendship.objects.filter(models.Q(user1=user) | models.Q(user2=user))
        friends_ids = [f.user2.id if f.user1 == user else f.user1.id for f in friendships]
        # Friendship alone doesn't grant access: the same-challenge/same-gym
        # rule still applies to what a friend posted.
        return (
            ChallengeFeed.objects.filter(user__id__in=friends_ids)
            .filter(viewable_content_q(user))
            .distinct()
            .order_by('-created_at')
        )


class FriendsVictoryReelsView(ListAPIView):
    """
    API view to list all victory reels by friends across all challenges.
    """
    serializer_class = VictoryReelSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        friendships = Friendship.objects.filter(models.Q(user1=user) | models.Q(user2=user))
        friends_ids = [f.user2.id if f.user1 == user else f.user1.id for f in friendships]
        # Friendship alone doesn't grant access: the same-challenge/same-gym
        # rule still applies to what a friend posted.
        return (
            VictoryReel.objects.filter(user__id__in=friends_ids)
            .filter(viewable_content_q(user))
            .distinct()
            .order_by('-created_at')
        )
