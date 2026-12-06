from datetime import timedelta
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.generics import RetrieveUpdateAPIView
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.throttling import UserRateThrottle
from rest_framework.parsers import MultiPartParser, FormParser
from api.models.user.user import UserProfile
from api.serializers.user_serializer import UserProfileSerializer
from api.models.challenge import VictoryReel, ChallengeParticipant, RepLog

class UserProfileDetailView(RetrieveUpdateAPIView):
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]  # Support file uploads

    def get_object(self):
        # Retrieve the currently authenticated user's profile
        return self.request.user

class ChangePasswordThrottle(UserRateThrottle):
    scope = 'auth'


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ChangePasswordThrottle]

    def post(self, request):
        user = request.user
        old_password = request.data.get("old_password") or ""
        new_password = request.data.get("new_password") or ""

        if not user.check_password(old_password):
            return Response({"error": "Old password is incorrect."}, status=400)

        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            return Response({"error": list(exc.messages)}, status=400)

        # Update password
        user.set_password(new_password)
        user.save()

        return Response({"message": "Password updated successfully."}, status=200)


class UserStatisticsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        # Count VictoryReels as workouts
        total_workouts = VictoryReel.objects.posted().filter(user=user).count()
        # Count challenges participated in
        challenges_joined = ChallengeParticipant.objects.filter(user=user).count()
        # Streak: consecutive days the user logged reps across any challenge
        logged_dates = set(
            RepLog.objects.filter(user=user)
            .values_list('logged_at', flat=True)
        )
        streak = 0
        current = timezone.now().date()
        while current in logged_dates:
            streak += 1
            current -= timedelta(days=1)

        return Response({
            'total_workouts': total_workouts,
            'challenges_joined': challenges_joined,
            'streak': streak,
        })
