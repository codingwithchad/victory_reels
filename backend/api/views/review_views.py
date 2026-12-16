# api/views/review_views.py
#
# Coach review, by exception. The counter helps and the coach decides, but a
# coach can't watch every attempt from 100+ athletes. So the review queue
# lists only the attempts worth a look:
#
#   - "mismatch": the athlete's count (claimed_reps) and the auto count
#     (detected_reps) disagree, including when the counter saw nothing.
#   - "top": the best attempt of each of the top athletes, since that's
#     where a wrong count changes the standings.
#
# The coach watches the video and rules on the count that stands
# (verified_reps). Only the challenge's coach (its creator) can see the queue
# or review, whether or not they take part.

from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.models.challenge import Challenge, VictoryReel
from api.serializers.challenge_serializers import (
    ReelReviewSerializer,
    VictoryReelSerializer,
)
from api.views.visibility import is_challenge_coach

# How many of the leaderboard's top athletes get their best attempt checked.
TOP_ATHLETES_TO_REVIEW = 3


def _coached_challenge_or_404(user, challenge_id):
    challenge = Challenge.objects.filter(id=challenge_id).first()
    # 404, not 403: the queue's existence is the coach's business.
    if challenge is None or not is_challenge_coach(user, challenge):
        raise NotFound('Challenge not found.')
    return challenge


def top_attempt_ids(challenge, limit=TOP_ATHLETES_TO_REVIEW):
    """The best posted attempt of each of the `limit` best athletes, by the
    count that stands (the coach's ruling, else the athlete's claim, else the
    auto count)."""
    reels = (
        VictoryReel.objects.posted()
        .filter(challenge=challenge)
        .annotate(score=Coalesce('verified_reps', 'claimed_reps', 'detected_reps'))
        .filter(score__isnull=False)
        .order_by('-score', 'created_at')
        .values_list('id', 'user_id')
    )
    best, seen_users = [], set()
    for reel_id, user_id in reels:
        if user_id in seen_users:
            continue
        seen_users.add(user_id)
        best.append(reel_id)
        if len(best) == limit:
            break
    return set(best)


def review_reasons(reel, top_ids):
    reasons = []
    if reel.counts_disagree:
        reasons.append('mismatch')
    if reel.id in top_ids:
        reasons.append('top')
    return reasons


class ChallengeReviewQueueView(APIView):
    """GET /api/challenges/<id>/review/?show=flagged|all

    flagged (default): unreviewed attempts with a review reason.
    all: every posted attempt, reviewed or not, each with its reasons.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, challenge_id):
        challenge = _coached_challenge_or_404(request.user, challenge_id)
        show = request.query_params.get('show', 'flagged')
        if show not in ('flagged', 'all'):
            return Response({'detail': 'show must be "flagged" or "all".'},
                            status=status.HTTP_400_BAD_REQUEST)

        reels = list(
            VictoryReel.objects.posted()
            .filter(challenge=challenge)
            .select_related('user', 'challenge')
            .order_by('-created_at')
        )
        top_ids = top_attempt_ids(challenge)
        items = []
        flagged_count = 0
        for reel in reels:
            reasons = review_reasons(reel, top_ids)
            needs_review = bool(reasons) and not reel.is_reviewed
            flagged_count += needs_review
            if show == 'flagged' and not needs_review:
                continue
            items.append((reel, reasons, needs_review))

        serializer_context = {'request': request}
        results = []
        for reel, reasons, needs_review in items:
            data = VictoryReelSerializer(reel, context=serializer_context).data
            data['review_reasons'] = reasons
            data['needs_review'] = needs_review
            results.append(data)

        return Response({
            'challenge': str(challenge.id),
            'flagged_count': flagged_count,
            'reviewed_count': sum(1 for r in reels if r.is_reviewed),
            'total_count': len(reels),
            'results': results,
        })


class ReviewReelView(APIView):
    """POST /api/challenges/reels/<reel_id>/review/
    body: {"verified_reps": 18, "review_note": "two were short"}

    The coach's ruling replaces any earlier one."""
    permission_classes = [IsAuthenticated]

    def post(self, request, reel_id):
        reel = get_object_or_404(
            VictoryReel.objects.posted().select_related('challenge', 'user'),
            id=reel_id,
        )
        if not is_challenge_coach(request.user, reel.challenge):
            raise NotFound('Not found.')

        serializer = ReelReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reel.verified_reps = serializer.validated_data['verified_reps']
        reel.review_note = serializer.validated_data['review_note']
        reel.reviewed_by = request.user
        reel.reviewed_at = timezone.now()
        reel.save(update_fields=['verified_reps', 'review_note', 'reviewed_by', 'reviewed_at'])

        if reel.user_id != request.user.id:
            from api.notifications import notify_reel_reviewed
            notify_reel_reviewed(reel)

        return Response(VictoryReelSerializer(reel, context={'request': request}).data)
