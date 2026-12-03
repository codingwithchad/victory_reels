from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from api.models.challenge import ChallengeFeed, VictoryReel
from api.models import Friendship
from api.serializers.challenge_serializers import ChallengeFeedSerializer, VictoryReelSerializer
from django.db import models
from api.views.visibility import participant_content_q, viewable_reels_q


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
        # Friendship alone doesn't grant access: feed posts are visible to
        # the challenge's participants only.
        return (
            ChallengeFeed.objects.filter(user__id__in=friends_ids)
            .filter(participant_content_q(user))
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
        # Friendship alone doesn't grant access: the normal reel rule applies
        # (visibility.py), including post-to-unlock in the serializer.
        return (
            VictoryReel.objects.filter(user__id__in=friends_ids)
            .filter(viewable_reels_q(user))
            .distinct()
            .select_related('user', 'challenge')
            .order_by('-created_at')
        )
