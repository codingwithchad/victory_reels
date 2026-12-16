"""
Create demo accounts and content for local development and live demos.

    python manage.py seed_demo
    python manage.py seed_demo --password 'something-else'

Creates (or refreshes) a demo gym and three active challenges, so you can log in
on the phone and go straight to recording:

  demo  the gym's owner (admin): takes part, and runs every challenge
  coach a coach who runs every challenge but doesn't take part
  alex, sam  athletes Safe to run again:
existing objects are reused and the demo users' passwords are reset to the one given.

Refuses to run unless DEBUG is on, so it can never touch a production database.
"""
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from api.models.challenge import Challenge, ChallengeParticipant
from api.models.gym import Gym, GymMembership

DEFAULT_PASSWORD = 'VictoryDemo!2026'
GYM_NAME = 'Victory Demo Gym'

# username, first name, last name, gym role, takes part?
USERS = [
    ('demo', 'Demo', 'Athlete', GymMembership.ROLE_ADMIN, True),
    ('coach', 'Casey', 'Coach', GymMembership.ROLE_COACH, False),
    ('alex', 'Alex', 'Rivera', GymMembership.ROLE_MEMBER, True),
    ('sam', 'Sam', 'Chen', GymMembership.ROLE_MEMBER, True),
]

CHALLENGES = [
    {
        'title': '60-Second Pushup Max',
        'description': 'As many clean pushups as you can in 60 seconds.',
        'challenge_type': Challenge.PUSHUPS,
        'attempt_seconds': 60,
        'difficulty': 'Medium',
    },
    {
        'title': '30-Second Squat Sprint',
        'description': 'Full-depth squats, 30 seconds on the clock.',
        'challenge_type': Challenge.SQUATS,
        'attempt_seconds': 30,
        'difficulty': 'Easy',
    },
    {
        'title': 'Longest Plank',
        'description': 'Hold a plank as long as you can, up to 2 minutes.',
        'challenge_type': Challenge.PLANK,
        'attempt_seconds': 120,
        'difficulty': 'Hard',
    },
]


class Command(BaseCommand):
    help = 'Create demo users, a demo gym and active challenges (DEBUG only).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--password',
            default=DEFAULT_PASSWORD,
            help=f'Password for every demo user (default: {DEFAULT_PASSWORD}).',
        )

    @transaction.atomic
    def handle(self, *args, password, **options):
        if not settings.DEBUG:
            raise CommandError('seed_demo only runs with DJANGO_DEBUG=True (local development).')

        User = get_user_model()
        users = []
        for username, first, last, _role, _takes_part in USERS:
            user, _ = User.objects.get_or_create(
                username=username,
                defaults={'first_name': first, 'last_name': last,
                          'email': f'{username}@example.com'},
            )
            user.set_password(password)
            user.save(update_fields=['password'])
            users.append(user)
        demo = users[0]

        gym, _ = Gym.objects.get_or_create(name=GYM_NAME, owner=demo)
        for user, (*_, role, _takes_part) in zip(users, USERS):
            GymMembership.objects.update_or_create(gym=gym, user=user, defaults={'role': role})
        staff = [u for u, spec in zip(users, USERS) if spec[3] in GymMembership.STAFF_ROLES]
        athletes = [u for u, spec in zip(users, USERS) if spec[4]]

        today = timezone.localdate()
        for spec in CHALLENGES:
            challenge, created = Challenge.objects.get_or_create(
                gym=gym,
                title=spec['title'],
                defaults={
                    **spec,
                    'created_by': demo,
                    'start_date': today,
                    'end_date': today + timedelta(days=30),
                    'duration': 30,
                    'max_participants': Challenge.MAX_PARTICIPANTS_LIMIT,
                },
            )
            if not created and challenge.end_date < today:
                # Keep old seeds usable: push the window forward instead of
                # leaving an expired challenge behind.
                challenge.start_date = today
                challenge.end_date = today + timedelta(days=30)
                challenge.save(update_fields=['start_date', 'end_date'])
            challenge.coaches.add(*staff)
            for user in athletes:
                ChallengeParticipant.objects.get_or_create(user=user, challenge=challenge)

        self.stdout.write(self.style.SUCCESS('Demo data ready.'))
        self.stdout.write(f'  Gym:        {gym.name} (invite code {gym.invite_code})')
        self.stdout.write(f'  Challenges: {", ".join(c["title"] for c in CHALLENGES)}')
        self.stdout.write(f'  Log in as:  {", ".join(u.username for u in users)}'
                          ' (demo and coach have the coach section)')
        self.stdout.write(f'  Password:   {password}')
