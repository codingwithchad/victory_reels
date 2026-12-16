# api/views/coach_views.py
#
# The coach section's API, under /api/coach/. Only a gym's coaches and admins
# get in (api/coaching.py); the athlete app never calls these.
#
#   me                        what coach access you have, by gym
#   challenges                the challenges you run (admins: all at their
#                             gyms); create one
#   challenges/<id>           details; change its coaches, standard, etc.
#   challenges/<id>/demos/<m> set or remove the demo for a movement
#   reviews                   one shared review list across the challenges
#                             you run; any of a challenge's coaches can take
#                             any attempt off it
#   reviews/<reel_id>         rule on an attempt's count
#   gyms/<id>/staff           the gym's members and roles; admins promote
#
# Review by exception: an attempt needs review when the athlete's count and
# the auto count disagree ("mismatch"), or when it's the best attempt of one
# of the challenge's leading athletes ("top"). Once any coach rules on it, it
# drops off the list.

from django.db.models import Count, F, Q, Window
from django.db.models.functions import Coalesce, RowNumber
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, serializers, status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.coaching import (
    can_create_gym,
    can_manage_challenge,
    has_coach_access,
    is_challenge_coach,
    is_gym_admin,
    is_gym_staff,
)
from api.models.challenge import Challenge, ChallengeDemo, ChallengeParticipant, VictoryReel
from api.models.gym import GymMembership
from api.serializers.challenge_serializers import (
    ChallengeDemoSerializer,
    CoachChallengeSerializer,
    ReelReviewSerializer,
    VictoryReelSerializer,
)
from api.serializers.video_serializer import ALLOWED_VIDEO_EXTENSIONS, MAX_VIDEO_SIZE_BYTES

# How many of a challenge's leading athletes get their best attempt checked.
TOP_ATHLETES_TO_REVIEW = 3


class HasCoachAccess(BasePermission):
    """The coach section is for gym coaches and admins only."""
    message = 'The coach section is for gym coaches and admins.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated
                    and has_coach_access(request.user))


COACH_PERMISSIONS = [IsAuthenticated, HasCoachAccess]


# ── Review rules ─────────────────────────────────────────────────────────────
#
# Written to run in the database, so the list stays fast as challenges grow:
# window functions pick each challenge's leaders, the filter happens in SQL,
# and the list is paginated.

# The athlete's count and the auto count disagree (including when the counter
# saw nothing). Mirrors VictoryReel.counts_disagree.
MISMATCH_Q = Q(claimed_reps__isnull=False) & (
    Q(detected_reps__isnull=True) | ~Q(claimed_reps=F('detected_reps'))
)

# The count that stands: the coach's ruling, else the athlete's claim, else
# the auto count.
STANDING_COUNT = Coalesce('verified_reps', 'claimed_reps', 'detected_reps')


def top_attempt_ids(challenges, limit=TOP_ATHLETES_TO_REVIEW):
    """For each challenge, the best posted attempt of each of its `limit` best
    athletes. `challenges` is a challenge, or a queryset/list of them. Two
    window functions in SQL: rank each athlete's attempts, keep their best,
    then rank those per challenge and keep the top `limit`."""
    if isinstance(challenges, Challenge):
        challenges = [challenges]
    best_per_athlete = (
        VictoryReel.objects.posted()
        .filter(challenge__in=challenges)
        .annotate(score=STANDING_COUNT)
        .filter(score__isnull=False)
        .annotate(athlete_rank=Window(
            RowNumber(),
            partition_by=[F('challenge_id'), F('user_id')],
            order_by=[F('score').desc(), F('created_at').asc()],
        ))
        .filter(athlete_rank=1)
        .values('id')
    )
    leaders = (
        VictoryReel.objects.filter(id__in=best_per_athlete)
        .annotate(score=STANDING_COUNT)
        .annotate(place=Window(
            RowNumber(),
            partition_by=[F('challenge_id')],
            order_by=[F('score').desc(), F('created_at').asc()],
        ))
        .filter(place__lte=limit)
        .values_list('id', flat=True)
    )
    return set(leaders)


def needs_review_q(top_ids):
    """Posted and unreviewed, with a reason: counts disagree, or a leader's best."""
    return Q(reviewed_at__isnull=True) & (MISMATCH_Q | Q(id__in=top_ids))


def review_reasons(reel, top_ids):
    reasons = []
    if reel.counts_disagree:
        reasons.append('mismatch')
    if reel.id in top_ids:
        reasons.append('top')
    return reasons


def flagged_counts(challenges):
    """{challenge_id: attempts waiting for review}, in two queries however
    many challenges there are."""
    top_ids = top_attempt_ids(challenges)
    rows = (
        VictoryReel.objects.posted()
        .filter(challenge__in=challenges)
        .filter(needs_review_q(top_ids))
        .values('challenge_id')
        .annotate(n=Count('id'))
    )
    return {row['challenge_id']: row['n'] for row in rows}


# ── Who you are in the coach section ─────────────────────────────────────────

class CoachMeView(APIView):
    """GET /api/coach/me/ — your coach access. Open to everyone signed in, so
    the app knows whether to show the way into the coach section."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        memberships = (
            GymMembership.objects.filter(user=request.user)
            .select_related('gym').order_by('gym__name')
        )
        gyms = [
            {'id': str(m.gym.id), 'name': m.gym.name, 'role': m.role}
            for m in memberships
        ]
        return Response({
            'user_id': request.user.id,
            'has_coach_access': any(g['role'] in GymMembership.STAFF_ROLES for g in gyms),
            'can_create_gym': can_create_gym(request.user),
            'gyms': gyms,
        })


# ── Challenges ───────────────────────────────────────────────────────────────

def coach_challenges_q(user):
    """Challenges you run, plus every challenge at a gym you admin."""
    admin_gyms = GymMembership.objects.filter(
        user=user, role=GymMembership.ROLE_ADMIN).values('gym_id')
    return Q(coaches=user) | Q(gym_id__in=admin_gyms)


class CoachChallengeListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/coach/challenges/"""
    serializer_class = CoachChallengeSerializer
    permission_classes = COACH_PERMISSIONS

    def get_queryset(self):
        # Paginated; related data fetched in bulk so a page costs a fixed
        # number of queries, not one per challenge.
        return (
            Challenge.objects.filter(coach_challenges_q(self.request.user))
            .distinct()
            .select_related('gym', 'created_by')
            .prefetch_related('coaches', 'demos')
            .annotate(participant_total=Count('challengeparticipant', distinct=True))
            .order_by('-start_date', 'title')
        )

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(self.filter_queryset(self.get_queryset()))
        context = {**self.get_serializer_context(), 'flagged_counts': flagged_counts(page)}
        data = self.get_serializer_class()(page, many=True, context=context).data
        return self.get_paginated_response(data)

    def perform_create(self, serializer):
        challenge = serializer.save(created_by=self.request.user)
        if serializer.validated_data.get('join_as_participant'):
            ChallengeParticipant.objects.create(user=self.request.user, challenge=challenge)


class CoachChallengeDetailView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/coach/challenges/<id>/ — its coaches and admins."""
    serializer_class = CoachChallengeSerializer
    permission_classes = COACH_PERMISSIONS
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_object(self):
        challenge = Challenge.objects.filter(id=self.kwargs['pk']).first()
        if challenge is None or not can_manage_challenge(self.request.user, challenge):
            raise NotFound('Challenge not found.')
        return challenge


# ── Demo videos ──────────────────────────────────────────────────────────────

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
        if bool(data.get('video_file')) == bool(data.get('video_url')):
            raise serializers.ValidationError('Send either a video file or a link, not both.')
        return data


class CoachDemoView(APIView):
    """PUT /api/coach/challenges/<id>/demos/<movement>/ — set the demo
    (multipart `video_file`, or `video_url`), replacing any earlier one.
    DELETE removes it. One demo per challenge per movement."""
    permission_classes = COACH_PERMISSIONS
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def _challenge(self, request, challenge_id, movement):
        challenge = Challenge.objects.filter(id=challenge_id).first()
        if challenge is None or not can_manage_challenge(request.user, challenge):
            raise NotFound('Challenge not found.')
        if movement not in challenge.movements():
            raise serializers.ValidationError(
                {'movement': f'{movement} is not a movement in this challenge.'})
        return challenge

    def put(self, request, challenge_id, movement):
        challenge = self._challenge(request, challenge_id, movement)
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
        return Response(ChallengeDemoSerializer(demo, context={'request': request}).data)

    def delete(self, request, challenge_id, movement):
        challenge = self._challenge(request, challenge_id, movement)
        demo = get_object_or_404(ChallengeDemo, challenge=challenge, movement=movement)
        if demo.video_file:
            demo.video_file.delete(save=False)
        demo.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


# ── The shared review list ───────────────────────────────────────────────────

class CoachReviewListView(generics.ListAPIView):
    """GET /api/coach/reviews/?challenge=<id>&show=flagged|all&page=N

    One list for all the coaches of each challenge: attempts from every
    challenge you run (or just one with ?challenge=), oldest first so the
    longest-waiting get done first. flagged (default) = still needs review;
    all = every posted attempt, with its reasons and who reviewed it.
    Paginated; the response also carries `flagged_count`."""
    permission_classes = COACH_PERMISSIONS
    serializer_class = VictoryReelSerializer

    def _challenges(self):
        challenges = Challenge.objects.filter(coaches=self.request.user)
        challenge_id = self.request.query_params.get('challenge')
        if challenge_id:
            challenges = challenges.filter(id=challenge_id)
            if not challenges.exists():
                raise NotFound('Challenge not found.')
        return challenges

    def list(self, request, *args, **kwargs):
        show = request.query_params.get('show', 'flagged')
        if show not in ('flagged', 'all'):
            return Response({'detail': 'show must be "flagged" or "all".'},
                            status=status.HTTP_400_BAD_REQUEST)
        challenges = self._challenges()
        top_ids = top_attempt_ids(challenges)
        posted = VictoryReel.objects.posted().filter(challenge__in=challenges)
        waiting = posted.filter(needs_review_q(top_ids))
        queryset = (
            (waiting if show == 'flagged' else posted)
            .select_related('user', 'challenge', 'reviewed_by')
            .order_by('created_at', 'id')
        )

        page = self.paginate_queryset(queryset)
        context = self.get_serializer_context()
        # You coach every challenge on this list, so none of its reels are
        # locked for you; say so up front instead of asking per challenge.
        context['_unlocked_challenges'] = {
            challenge_id: True for challenge_id in challenges.values_list('id', flat=True)
        }
        results = []
        for reel in page:
            data = VictoryReelSerializer(reel, context=context).data
            reasons = review_reasons(reel, top_ids)
            data.update({
                'challenge_title': reel.challenge.title,
                'challenge_type': reel.challenge.challenge_type,
                'review_reasons': reasons,
                'needs_review': bool(reasons) and not reel.is_reviewed,
                'reviewed_by': reel.reviewed_by.username if reel.reviewed_by else None,
            })
            results.append(data)
        response = self.get_paginated_response(results)
        response.data['flagged_count'] = waiting.count()
        return response


class CoachReviewReelView(APIView):
    """POST /api/coach/reviews/<reel_id>/
    body: {"verified_reps": 18, "review_note": "two were short"}

    Any of the challenge's coaches can rule; a later ruling replaces an
    earlier one."""
    permission_classes = COACH_PERMISSIONS

    def post(self, request, reel_id):
        reel = get_object_or_404(
            VictoryReel.objects.posted().select_related('challenge', 'user'), id=reel_id)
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


# ── Gym staff ────────────────────────────────────────────────────────────────

class GymStaffView(APIView):
    """GET /api/coach/gyms/<gym_id>/staff/ — the gym's members and roles, for
    picking who runs a challenge. Any coach or admin at the gym."""
    permission_classes = COACH_PERMISSIONS

    def get(self, request, gym_id):
        if not is_gym_staff(request.user, gym_id):
            raise NotFound('Gym not found.')
        memberships = (
            GymMembership.objects.filter(gym_id=gym_id)
            .select_related('user', 'gym').order_by('user__username')
        )
        return Response([
            {
                'id': m.user.id,
                'username': m.user.username,
                'role': m.role,
                'is_owner': m.user_id == m.gym.owner_id,
            }
            for m in memberships
        ])


class GymMemberRoleSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=GymMembership.ROLE_CHOICES)


class GymMemberRoleView(APIView):
    """PATCH /api/coach/gyms/<gym_id>/staff/<user_id>/ {"role": "coach"} —
    admins give or take away coach and admin roles. The owner always stays
    an admin."""
    permission_classes = COACH_PERMISSIONS

    def patch(self, request, gym_id, user_id):
        if not is_gym_staff(request.user, gym_id):
            raise NotFound('Gym not found.')
        if not is_gym_admin(request.user, gym_id):
            raise PermissionDenied('Only gym admins can change roles.')
        membership = get_object_or_404(
            GymMembership.objects.select_related('gym'), gym_id=gym_id, user_id=user_id)
        data = GymMemberRoleSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        role = data.validated_data['role']
        if membership.user_id == membership.gym.owner_id and role != GymMembership.ROLE_ADMIN:
            return Response({'detail': "The gym's owner is always an admin."},
                            status=status.HTTP_400_BAD_REQUEST)
        membership.role = role
        membership.save(update_fields=['role'])
        if role not in GymMembership.STAFF_ROLES:
            # No longer a coach here: stop running this gym's challenges.
            for challenge in Challenge.objects.filter(gym_id=gym_id, coaches=membership.user):
                challenge.coaches.remove(membership.user)
        return Response({'id': membership.user_id, 'username': membership.user.username,
                         'role': membership.role})
