from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.conf import settings
from django.utils import timezone
from datetime import timedelta

User = get_user_model()

class RegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('username', 'email')
        extra_kwargs = {'username': {'required': True}, 'email': {'required': True}}

    def create(self, validated_data):
        # Create the user with minimal details (we’ll handle the rest in onboarding)
        user = User.objects.create_user(**validated_data)
        return user
