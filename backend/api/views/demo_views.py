# api/views/demo_views.py
#
# Coach demonstration videos as athletes see them: one per challenge per
# movement, a video file or a link. A demo is the coach's content, not an
# athlete's attempt, so anyone who can see the challenge can watch it (the
# same rule as the challenge's detail page). Coaches set them in the coach
# section (api/views/coach_views.py).

from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.models.challenge import Challenge
from api.serializers.challenge_serializers import ChallengeDemoSerializer
from api.views.visibility import (
    user_can_discover_challenge,
    user_can_view_challenge_content,
)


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
