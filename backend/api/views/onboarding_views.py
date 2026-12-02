import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from api.models.user.user import UserProfile
from api.models import OnboardingSession, OnboardingProfile
from api.serializers import (
    OnboardingSessionSerializer, NameAndBirthdateSerializer,
    UsernameSerializer, ProfilePictureSerializer,
)
from api.throttles import AuthRateThrottle

logger = logging.getLogger(__name__)

class BasicDetailsView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]
    def put(self, request, session_id):
        # Fetch the session
        session = get_object_or_404(OnboardingSession, session_id=session_id)

        # Attempt to retrieve the profile; if it doesn't exist, create a new instance with default values
        try:
            profile = OnboardingProfile.objects.get(session=session)
            if profile.is_completed:
                return Response({"error": "This registration has already been completed."},
                                status=status.HTTP_400_BAD_REQUEST)
        except OnboardingProfile.DoesNotExist:
            profile = OnboardingProfile(
                session=session,
                username=f"default_{session.session_id.hex[:8]}",  # Generate a temporary unique username
                email=f"default_{session.session_id.hex[:8]}@example.com",  # Temporary unique email
            )

        serializer = NameAndBirthdateSerializer(profile, data=request.data)
        if serializer.is_valid():
            serializer.save()  # Save the validated data to the profile instance
            return Response({"message": "Basic details saved successfully."}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class UsernameView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]
    
    def put(self, request, session_id):
        session = get_object_or_404(OnboardingSession, session_id=session_id)
        profile = get_object_or_404(OnboardingProfile, session=session, is_completed=False)

        serializer = UsernameSerializer(profile, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "Username saved successfully."}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ProfilePictureView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]
    def put(self, request, session_id):
        session = get_object_or_404(OnboardingSession, session_id=session_id)
        profile = get_object_or_404(OnboardingProfile, session=session, is_completed=False)
        serializer = ProfilePictureSerializer(profile, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "Profile picture uploaded successfully."}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
class FinalizeRegistrationView(APIView):
    """Turn a completed onboarding session into a real account.

    Security notes:
    - Only ever CREATES a user. It never touches an existing account, so an
      onboarding session can't be used to overwrite someone else's password.
    - The raw password is validated and hashed straight into UserProfile; it is
      never written to OnboardingProfile.
    - After success the session is marked complete and can't be finalized
      (or edited) again.
    """
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    def put(self, request, session_id):
        onboarding_profile = get_object_or_404(
            OnboardingProfile.objects.select_related('session'),
            session__session_id=session_id,
        )

        if onboarding_profile.is_completed:
            return Response({"error": "This registration has already been completed."},
                            status=status.HTTP_400_BAD_REQUEST)

        email = (request.data.get("email") or "").strip().lower()
        password = request.data.get("password") or ""
        username = onboarding_profile.username

        if not username or username.startswith("default_"):
            return Response({"error": "Please choose a username first."},
                            status=status.HTTP_400_BAD_REQUEST)
        if not email or not password:
            return Response({"error": "Email and password are required."},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_email(email)
        except DjangoValidationError:
            return Response({"error": "Enter a valid email address."},
                            status=status.HTTP_400_BAD_REQUEST)

        # Same generic message for username/email collisions so this endpoint
        # can't be used to probe which emails are registered.
        if (UserProfile.objects.filter(username__iexact=username).exists()
                or UserProfile.objects.filter(email__iexact=email).exists()):
            return Response({"error": "An account with that username or email already exists."},
                            status=status.HTTP_400_BAD_REQUEST)

        candidate = UserProfile(username=username, email=email)
        try:
            validate_password(password, user=candidate)
        except DjangoValidationError as exc:
            return Response({"error": list(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with transaction.atomic():
                user = UserProfile.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=onboarding_profile.name or "",
                )
                if onboarding_profile.profile_picture:
                    user.profile_picture = onboarding_profile.profile_picture
                    user.save(update_fields=["profile_picture"])

                onboarding_profile.is_completed = True
                onboarding_profile.save(update_fields=["is_completed"])
        except IntegrityError:
            return Response({"error": "An account with that username or email already exists."},
                            status=status.HTTP_400_BAD_REQUEST)

        logger.info("Registration finalized for user id=%s", user.pk)
        return Response({"message": "Registration finalized"}, status=status.HTTP_200_OK)
