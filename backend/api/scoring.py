# api/scoring.py
#
# How an attempt scores, in one place.
#
# Every attempt carries one number: reps for pushups and squats, seconds held
# for plank. The number that stands is the coach's ruling if there is one,
# else the athlete's own count, else the on-device auto count. An athlete's
# place on a challenge's leaderboard comes from their best posted attempt.
from django.db.models import Count, Max
from django.db.models.functions import Coalesce

from api.models.challenge import Challenge, ChallengeParticipant, VictoryReel

STANDING_COUNT = Coalesce('verified_reps', 'claimed_reps', 'detected_reps')

UNIT_REPS = 'reps'
UNIT_SECONDS = 'sec'


def score_unit(challenge):
    return UNIT_SECONDS if challenge.challenge_type == Challenge.PLANK else UNIT_REPS


def leaderboard(challenge):
    """Every participant, best first: rank, best attempt and attempts posted.

    Athletes with the same best share a rank (1, 2, 2, 4). Those with no
    scored attempt yet come last, unranked. Two queries however many
    participants there are.
    """
    participants = list(
        ChallengeParticipant.objects.filter(challenge=challenge)
        .select_related('user').order_by('user__username')
    )
    stats = {
        row['user_id']: row
        for row in VictoryReel.objects.posted()
        .filter(challenge=challenge)
        .annotate(standing=STANDING_COUNT)
        .values('user_id')
        .annotate(best=Max('standing'), attempts=Count('id'))
    }
    unit = score_unit(challenge)
    rows = []
    for p in participants:
        s = stats.get(p.user_id, {})
        rows.append({
            'user_id': str(p.user_id),
            'username': p.user.username,
            'best': s.get('best'),
            'attempts': s.get('attempts', 0),
            'unit': unit,
        })
    rows.sort(key=lambda r: (r['best'] is None, -(r['best'] or 0), r['username']))

    rank = previous = None
    for place, row in enumerate(rows, start=1):
        if row['best'] is None:
            row['rank'] = None
        else:
            if row['best'] != previous:
                rank, previous = place, row['best']
            row['rank'] = rank
        row['score'] = None if row['best'] is None else f"{row['best']} {unit}"
        row['locked'] = False
    return rows


def locked_leaderboard(challenge):
    """The leaderboard for someone who hasn't posted today: who is taking
    part, in name order, with nothing that gives away a count or a place."""
    unit = score_unit(challenge)
    return [
        {'user_id': str(p.user_id), 'username': p.user.username, 'best': None,
         'attempts': None, 'unit': unit, 'rank': None, 'score': None, 'locked': True}
        for p in ChallengeParticipant.objects.filter(challenge=challenge)
        .select_related('user').order_by('user__username')
    ]
