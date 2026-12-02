from rest_framework import serializers
from ..models import OnboardingProfile, OnboardingSession
from django.core.validators import validate_email
from django.utils import timezone
from datetime import timedelta

class OnboardingSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = OnboardingSession
        fields = ['session_id']

class NameAndBirthdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = OnboardingProfile
        fields = ['name', 'birthdate']
        
    def validate_name(self, value):
        if not value.strip():
            raise serializers.ValidationError("Name cannot be empty.")
        return value
    
    def validate_birthdate(self, value):
        age_limit = timezone.now().date() - timedelta(days=18 * 365.25)
        if value > age_limit:
            raise serializers.ValidationError("You must be at least 18 years old.")
        return value

    def update(self, instance, validated_data):
        # If the instance has no primary key, save it first without update_fields
        if instance._state.adding:  # _state.adding is True if the instance is not saved
            instance.name = validated_data.get('name', instance.name)
            instance.birthdate = validated_data.get('birthdate', instance.birthdate)
            instance.save()  # Save the instance fully
        else:
            # Update only specific fields if the instance already exists
            instance.name = validated_data.get('name', instance.name)
            instance.birthdate = validated_data.get('birthdate', instance.birthdate)
            instance.save(update_fields=['name', 'birthdate'])  # Save only the specified fields
        return instance
    

class UsernameSerializer(serializers.ModelSerializer):
    class Meta:
        model = OnboardingProfile
        fields = ['username']

    def validate_username(self, value):
        from django.contrib.auth.validators import UnicodeUsernameValidator
        from api.models.user.user import UserProfile

        value = value.strip()
        if value.lower().startswith('default_'):
            raise serializers.ValidationError("That username isn't available.")
        UnicodeUsernameValidator()(value)
        # Must be unique among REAL accounts too, not just other onboarding
        # sessions (case-insensitive so "Chad" and "chad" can't coexist).
        if UserProfile.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("That username isn't available.")
        return value

class ProfilePictureSerializer(serializers.ModelSerializer):
    class Meta:
        model = OnboardingProfile
        fields = ['profile_picture']
