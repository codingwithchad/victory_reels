from datetime import date, timedelta

from django.db import IntegrityError
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.models.challenge import Challenge, ChallengeParticipant, RepLog
from api.serializers.challenge_serializers import RepLogSerializer


def _calculate_streak(user, challenge):
    """Return the current consecutive-day streak for a user in a challenge."""
    logged_dates = set(
        RepLog.objects.filter(user=user, challenge=challenge)
        .values_list('logged_at', flat=True)
    )
    streak = 0
    current = timezone.now().date()
    while current in logged_dates:
        streak += 1
        current -= timedelta(days=1)
    return streak


class LogRepsView(APIView):
    """POST /api/challenges/<challenge_id>/log-reps/"""
    permission_classes = [IsAuthenticated]

    def post(self, request, challenge_id):
        challenge = get_object_or_404(Challenge, pk=challenge_id)

        if not ChallengeParticipant.objects.filter(
                user=request.user, challenge=challenge).exists():
            return Response(
                {'detail': 'You are not a participant in this challenge.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        reps = request.data.get('reps_completed')
        if reps is None:
            return Response({'detail': 'reps_completed is required.'},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            reps = int(reps)
        except (TypeError, ValueError):
            return Response({'detail': 'reps_completed must be an integer.'},
                            status=status.HTTP_400_BAD_REQUEST)
        if reps <= 0:
            return Response(
                {'detail': 'reps_completed must be greater than 0.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        log_date_str = request.data.get('logged_at')
        if log_date_str:
            try:
                log_date = date.fromisoformat(log_date_str)
            except ValueError:
                return Response(
                    {'detail': 'logged_at must be YYYY-MM-DD.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            log_date = timezone.now().date()

        notes = request.data.get('notes', '')

        try:
            log, created = RepLog.objects.update_or_create(
                user=request.user,
                challenge=challenge,
                logged_at=log_date,
                defaults={'reps_completed': reps, 'notes': notes},
            )
        except IntegrityError:
            return Response(
                {'detail': 'Failed to save rep log.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = RepLogSerializer(log)
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class MyProgressView(APIView):
    """GET /api/challenges/<challenge_id>/my-progress/"""
    permission_classes = [IsAuthenticated]

    def get(self, request, challenge_id):
        challenge = get_object_or_404(Challenge, pk=challenge_id)

        logs = RepLog.objects.filter(
            user=request.user, challenge=challenge
        ).order_by('-logged_at')

        total_reps = sum(l.reps_completed for l in logs)
        streak = _calculate_streak(request.user, challenge)

        return Response({
            'streak': streak,
            'total_reps': total_reps,
            'daily_reps_required': challenge.daily_reps_required,
            'logs': RepLogSerializer(logs, many=True).data,
        })
