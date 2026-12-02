# api/views/visibility.py
#
# The one visibility rule for challenge content (videos, reels, feed):
# you can see it if you're in the SAME CHALLENGE or at the SAME GYM.
#
# Every endpoint that returns challenge content goes through these helpers so
# the rule is enforced in exactly one place, server-side.

from django.db.models import Q

from api.models.challenge import ChallengeParticipant, VictoryReel
from api.models.gym import GymMembership


def is_challenge_participant(user, challenge):
    return ChallengeParticipant.objects.filter(
        user=user, challenge=challenge
    ).exists()


def is_gym_member(user, challenge):
    """True when the challenge belongs to a gym and the user is a member."""
    if not challenge.gym_id:
        return False
    return GymMembership.objects.filter(
        gym_id=challenge.gym_id, user=user
    ).exists()


def user_can_view_challenge_content(user, challenge):
    return is_challenge_participant(user, challenge) or is_gym_member(user, challenge)


def user_can_discover_challenge(user, challenge):
    """Can this user see that the challenge exists (and join it)?

    Gym challenges are only discoverable by members of that gym; challenges
    without a gym are open.
    """
    return not challenge.gym_id or is_gym_member(user, challenge)


def discoverable_challenges_q(user):
    """Queryset filter matching user_can_discover_challenge()."""
    return Q(gym__isnull=True) | Q(gym__memberships__user=user)


def viewable_content_q(user, prefix='challenge__'):
    """Queryset filter matching user_can_view_challenge_content() for models
    that point at a challenge (reels, feed posts, videos)."""
    return (
        Q(**{f'{prefix}challengeparticipant__user': user})
        | Q(**{f'{prefix}gym__memberships__user': user})
    )


def reels_locked_for(user, challenge):
    """Post-to-unlock: competitors see others' reels only after posting their
    own. Gym-member lurkers who never joined are not locked."""
    return (
        is_challenge_participant(user, challenge)
        and not VictoryReel.objects.filter(challenge=challenge, user=user).exists()
    )
