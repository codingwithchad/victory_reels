from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from api.models.session import OnboardingSession
from rest_framework.permissions import AllowAny
from api.serializers.session_serializer import OnboardingSessionSerializer
from api.throttles import AuthRateThrottle

class InitializeSessionView(APIView):
    """
    Initialize an onboarding session.
    """
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        session = OnboardingSession.objects.create()
        serializer = OnboardingSessionSerializer(session)
        return Response({"session_id": session.session_id}, status=status.HTTP_201_CREATED)
