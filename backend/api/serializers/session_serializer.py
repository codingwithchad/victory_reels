from rest_framework import serializers
from api.models.session import OnboardingSession

class OnboardingSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = OnboardingSession
        fields = ['session_id']
