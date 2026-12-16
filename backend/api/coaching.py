# api/coaching.py
#
# Who has coaching access, in one place.
#
# Coaching is a role at a gym (GymMembership.role): members take part;
# coaches create challenges and run the ones they're assigned to; admins (the
# owner and anyone they promote) also manage the gym's staff and every
# challenge at the gym. Only coaches and admins see the app's coach section,
# and only they create challenges: the general public joins and records.
#
# Each challenge lists the coaches running it (Challenge.coaches). Those
# coaches, and only they, see every attempt unlocked and work through the
# challenge's review list (see api/views/visibility.py).

from api.models.gym import Gym, GymMembership


def can_create_gym(user):
    """Anyone can start a gym today; starting one makes you its admin. Kept
    as the single gate so it can later depend on a paid plan."""
    return True


def gym_role(user, gym_id):
    membership = GymMembership.objects.filter(gym_id=gym_id, user=user).only('role').first()
    return membership.role if membership else None


def is_gym_staff(user, gym_id):
    """Coach or admin at this gym."""
    return gym_role(user, gym_id) in GymMembership.STAFF_ROLES


def is_gym_admin(user, gym_id):
    return gym_role(user, gym_id) == GymMembership.ROLE_ADMIN


def staff_gyms(user):
    """Gyms where the user is a coach or admin."""
    return Gym.objects.filter(
        memberships__user=user, memberships__role__in=GymMembership.STAFF_ROLES,
    ).distinct()


def has_coach_access(user):
    """Gets the coach section at all."""
    return GymMembership.objects.filter(
        user=user, role__in=GymMembership.STAFF_ROLES,
    ).exists()


def can_create_challenge(user, gym):
    """Creating challenges is for a gym's coaches and admins."""
    return gym is not None and is_gym_staff(user, gym.id)


def is_challenge_coach(user, challenge):
    """Assigned to run this challenge."""
    return challenge.coaches.filter(pk=user.pk).exists()


def can_manage_challenge(user, challenge):
    """Change a challenge's coaches, standard or demo: its own coaches, and
    the gym's admins."""
    return is_challenge_coach(user, challenge) or (
        challenge.gym_id is not None and is_gym_admin(user, challenge.gym_id)
    )
