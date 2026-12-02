from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.models.challenge import Challenge, ChallengeParticipant, ChallengeInvite
from api.serializers.challenge_serializers import ChallengeInviteSerializer
from api.views.visibility import user_can_discover_challenge

User = get_user_model()


class JoinChallengeView(APIView):
    """POST /api/challenges/<id>/join/"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        challenge = get_object_or_404(Challenge, pk=pk)

        # Gym challenges are for that gym's members. (Accepting an invite from
        # the creator goes through RespondToInviteView instead.)
        has_invite = ChallengeInvite.objects.filter(
            recipient=request.user, challenge=challenge,
            status=ChallengeInvite.STATUS_PENDING,
        ).exists()
        if not has_invite and not user_can_discover_challenge(request.user, challenge):
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)

        if ChallengeParticipant.objects.filter(
                user=request.user, challenge=challenge).exists():
            return Response(
                {'detail': 'You are already a participant.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        current_count = ChallengeParticipant.objects.filter(
            challenge=challenge).count()
        if current_count >= challenge.max_participants:
            return Response(
                {'detail': 'Challenge is full.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        from django.utils import timezone
        today = timezone.now().date()
        if challenge.end_date < today:
            return Response(
                {'detail': 'Challenge has already ended.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ChallengeParticipant.objects.create(
            user=request.user, challenge=challenge)

        # Accept any pending invite for this user+challenge
        ChallengeInvite.objects.filter(
            recipient=request.user,
            challenge=challenge,
            status=ChallengeInvite.STATUS_PENDING,
        ).update(status=ChallengeInvite.STATUS_ACCEPTED)

        return Response({'detail': 'Joined successfully.'},
                        status=status.HTTP_201_CREATED)


class LeaveChallengeView(APIView):
    """DELETE /api/challenges/<id>/leave/"""
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        challenge = get_object_or_404(Challenge, pk=pk)

        if challenge.created_by == request.user:
            return Response(
                {'detail': 'The creator cannot leave their own challenge.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        participant = ChallengeParticipant.objects.filter(
            user=request.user, challenge=challenge).first()
        if not participant:
            return Response(
                {'detail': 'You are not a participant.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        participant.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class InviteToChallengeView(APIView):
    """POST /api/challenges/<id>/invite/  body: { "user_id": "<uuid>" }"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        challenge = get_object_or_404(Challenge, pk=pk)

        if challenge.created_by != request.user:
            return Response(
                {'detail': 'Only the challenge creator can send invites.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        user_id = request.data.get('user_id')
        if not user_id:
            return Response({'detail': 'user_id is required.'},
                            status=status.HTTP_400_BAD_REQUEST)

        recipient = get_object_or_404(User, pk=user_id)

        if recipient == request.user:
            return Response({'detail': 'Cannot invite yourself.'},
                            status=status.HTTP_400_BAD_REQUEST)

        if ChallengeParticipant.objects.filter(
                user=recipient, challenge=challenge).exists():
            return Response(
                {'detail': 'User is already a participant.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        invite, created = ChallengeInvite.objects.get_or_create(
            sender=request.user,
            recipient=recipient,
            challenge=challenge,
            defaults={'status': ChallengeInvite.STATUS_PENDING},
        )

        if not created:
            if invite.status == ChallengeInvite.STATUS_PENDING:
                return Response(
                    {'detail': 'Invite already sent.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            # Re-invite someone who declined
            invite.status = ChallengeInvite.STATUS_PENDING
            invite.save(update_fields=['status'])

        return Response(ChallengeInviteSerializer(invite).data,
                        status=status.HTTP_201_CREATED)


class PendingInvitesView(APIView):
    """GET /api/challenges/invites/  — pending invites for the current user"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        invites = ChallengeInvite.objects.filter(
            recipient=request.user,
            status=ChallengeInvite.STATUS_PENDING,
        ).select_related('sender', 'challenge')
        return Response(ChallengeInviteSerializer(invites, many=True).data)


class RespondToInviteView(APIView):
    """POST /api/challenges/invites/<id>/respond/  body: { "action": "accept"|"decline" }"""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        invite = get_object_or_404(
            ChallengeInvite, pk=pk, recipient=request.user)

        if invite.status != ChallengeInvite.STATUS_PENDING:
            return Response(
                {'detail': 'Invite already responded to.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        action = request.data.get('action')
        if action == 'accept':
            # Reuse join logic: check capacity and end date
            challenge = invite.challenge
            from django.utils import timezone
            if challenge.end_date < timezone.now().date():
                return Response({'detail': 'Challenge has already ended.'},
                                status=status.HTTP_400_BAD_REQUEST)

            current_count = ChallengeParticipant.objects.filter(
                challenge=challenge).count()
            if current_count >= challenge.max_participants:
                return Response({'detail': 'Challenge is full.'},
                                status=status.HTTP_400_BAD_REQUEST)

            ChallengeParticipant.objects.get_or_create(
                user=request.user, challenge=challenge)
            invite.status = ChallengeInvite.STATUS_ACCEPTED

        elif action == 'decline':
            invite.status = ChallengeInvite.STATUS_DECLINED
        else:
            return Response(
                {'detail': 'action must be "accept" or "decline".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        invite.save(update_fields=['status'])
        return Response(ChallengeInviteSerializer(invite).data)
