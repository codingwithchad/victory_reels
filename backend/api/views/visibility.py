# api/views/visibility.py
#
# The one visibility rule for challenge content (videos, reels, feed).
# Private by default, BeReal-style:
#
#   1. Only the challenge's participants see its content.
#   2. A participant sees other people's reels only after posting their own
#      reel *today*. Until then those reels arrive locked: no video, caption
#      or counts (see VictoryReelSerializer). A reel counts as posted once it
#      has finished processing (VictoryReel.objects.posted()); uploads still
#      processing, or failed, never appear in anyone's feed.
#   3. Opening up is opt-in on both sides. The challenge's creator (the coach)
#      can mark a gym challenge `open_to_gym`, and each athlete can mark a reel
#      `share_with_gym`. Only when BOTH are set is that reel visible, unlocked,
#      to every member of the gym, including participants who haven't posted.
#   4. The coaches assigned to run a challenge (Challenge.coaches) see every
#      posted reel, unlocked, so they can review attempts. Being a coach at
#      the gym isn't enough: only the challenge's own coaches. Taking part as
#      an athlete is separate and optional. Roles live in api/coaching.py.
#
# Every endpoint that returns challenge content goes through these helpers so
# the rule is enforced in exactly one place, server-side. "Today" is the
# server's date (settings.TIME_ZONE).

from django.db.models import Q
from django.utils import timezone

from api.models.challenge import ChallengeParticipant, VictoryReel
from api.models.gym import GymMembership


def is_challenge_participant(user, challenge):
    return ChallengeParticipant.objects.filter(
        user=user, challenge=challenge
    ).exists()


def is_challenge_coach(user, challenge):
    """Assigned to run this challenge (whether or not they take part)."""
    from api.coaching import is_challenge_coach as _is_coach
    return _is_coach(user, challenge)


def is_gym_member(user, challenge):
    """True when the challenge belongs to a gym and the user is a member."""
    if not challenge.gym_id:
        return False
    return GymMembership.objects.filter(
        gym_id=challenge.gym_id, user=user
    ).exists()


def is_open_to_gym(challenge):
    """The coach opened this challenge to its gym (athletes still opt in)."""
    return bool(challenge.open_to_gym and challenge.gym_id)


def user_can_view_challenge_content(user, challenge):
    """Its coaches and participants always; other gym members only if the
    coach opened it."""
    return (
        is_challenge_coach(user, challenge)
        or is_challenge_participant(user, challenge)
        or (is_open_to_gym(challenge) and is_gym_member(user, challenge))
    )


def user_can_discover_challenge(user, challenge):
    """Can this user see that the challenge exists (and join it)?

    Gym challenges are only discoverable by members of that gym; challenges
    without a gym are open.
    """
    return not challenge.gym_id or is_gym_member(user, challenge)


def discoverable_challenges_q(user):
    """Queryset filter matching user_can_discover_challenge()."""
    return Q(gym__isnull=True) | Q(gym__memberships__user=user)


def participant_content_q(user, prefix='challenge__'):
    """Content (feed posts) only the challenge's participants and coach may see."""
    return (Q(**{f'{prefix}challengeparticipant__user': user})
            | Q(**{f'{prefix}coaches': user}))


# A reel both sides opted in to share with the gym.
SHARED_REEL_Q = Q(
    share_with_gym=True,
    challenge__open_to_gym=True,
    challenge__gym__isnull=False,
)


def viewable_reels_q(user):
    """Reels this user may receive at all (some may still arrive locked):
    every posted reel in the challenges they take part in or coach, plus
    posted reels shared with their gym. Uploads still processing, or failed,
    are never in a feed."""
    posted = Q(status=VictoryReel.STATUS_PROCESSED)
    return posted & (
        Q(challenge__challengeparticipant__user=user)
        | Q(challenge__coaches=user)
        | (SHARED_REEL_Q & Q(challenge__gym__memberships__user=user))
    )


def is_shared_reel(reel):
    return bool(reel.share_with_gym and is_open_to_gym(reel.challenge))


def has_posted_today(user, challenge_id):
    return VictoryReel.objects.posted().filter(
        challenge_id=challenge_id,
        user=user,
        created_at__date=timezone.localdate(),
    ).exists()


def reel_locked_for(user, reel, cache=None):
    """Post-to-unlock, per day. Your own reels, shared reels, and every reel
    in a challenge you coach are never locked; anything else stays locked
    until you've posted in that challenge today. `cache` (challenge_id ->
    unlocked?) saves queries in lists."""
    if reel.user_id == user.id or is_shared_reel(reel):
        return False

    def unlocked():
        return (is_challenge_coach(user, reel.challenge)
                or has_posted_today(user, reel.challenge_id))

    if cache is None:
        return not unlocked()
    if reel.challenge_id not in cache:
        cache[reel.challenge_id] = unlocked()
    return not cache[reel.challenge_id]
