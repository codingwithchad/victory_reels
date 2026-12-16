# api/models/gym.py
#
# The gym is the social boundary of Victory Reels: gyms sign up, members join
# the gym in-app, and only gym members can find and join its challenges.
# Videos stay private to each challenge unless the coach opens the challenge
# to the gym and the athlete opts in (api/views/visibility.py). No billing in MVP.

import uuid

from django.conf import settings
from django.db import models


def generate_invite_code():
    """Short shareable code the gym owner hands to members so they can join."""
    return uuid.uuid4().hex[:8].upper()


class Gym(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    # Members join by entering this code (shared by the gym owner).
    invite_code = models.CharField(
        max_length=12, unique=True, default=generate_invite_code
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='owned_gyms',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class GymMembership(models.Model):
    # What the member can do at this gym. Members join challenges and record.
    # Coaches also create challenges, run the ones they're assigned to, and
    # review attempts: they get the coach section. Admins (the gym's owner and
    # whoever they promote) also manage the gym's staff and all its
    # challenges. Rules live in api/coaching.py.
    ROLE_MEMBER = 'member'
    ROLE_COACH = 'coach'
    ROLE_ADMIN = 'admin'
    ROLE_CHOICES = [
        (ROLE_MEMBER, 'Member'),
        (ROLE_COACH, 'Coach'),
        (ROLE_ADMIN, 'Admin'),
    ]
    STAFF_ROLES = (ROLE_COACH, ROLE_ADMIN)

    gym = models.ForeignKey(Gym, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='gym_memberships',
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=ROLE_MEMBER)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('gym', 'user')
        ordering = ['-joined_at']

    def __str__(self):
        return f"{self.user.username} @ {self.gym.name}"
