from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
import base64

from api.throttles import AuthRateThrottle

User = get_user_model()
_token_generator = PasswordResetTokenGenerator()


def _encode_uid(user_pk):
    return base64.urlsafe_b64encode(str(user_pk).encode()).decode()


def _decode_uid(uid_b64):
    try:
        return base64.urlsafe_b64decode(uid_b64.encode()).decode()
    except Exception:
        return None


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    # throttle_scope alone is a no-op unless ScopedRateThrottle is enabled;
    # use the explicit auth throttle so reset can't be brute-forced/spammed.
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        email = request.data.get('email', '').strip().lower()
        if not email:
            return Response({'error': 'Email is required.'}, status=status.HTTP_400_BAD_REQUEST)

        # Always return 200 to avoid leaking which emails are registered
        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            return Response({'detail': 'If that email is registered, a reset link has been sent.'})

        token = _token_generator.make_token(user)
        uid = _encode_uid(user.pk)

        reset_link = f"{settings.PASSWORD_RESET_BASE_URL}?uid={uid}&token={token}"

        send_mail(
            subject='Reset your Victory Reels password',
            message=(
                f'Hi {user.username},\n\n'
                f'Tap the link below to reset your password. '
                f'It expires in 1 hour.\n\n'
                f'{reset_link}\n\n'
                f'If you did not request this, ignore this email.'
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )

        return Response({'detail': 'If that email is registered, a reset link has been sent.'})


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    # throttle_scope alone is a no-op unless ScopedRateThrottle is enabled;
    # use the explicit auth throttle so reset can't be brute-forced/spammed.
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        uid = request.data.get('uid', '')
        token = request.data.get('token', '')
        new_password = request.data.get('new_password', '')

        if not uid or not token or not new_password:
            return Response(
                {'error': 'uid, token, and new_password are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        pk = _decode_uid(uid)
        if pk is None:
            return Response({'error': 'Invalid reset link.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = User.objects.get(pk=pk)
        except (User.DoesNotExist, ValueError, TypeError):
            return Response({'error': 'Invalid reset link.'}, status=status.HTTP_400_BAD_REQUEST)

        if not _token_generator.check_token(user, token):
            return Response(
                {'error': 'Reset link is invalid or has expired.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as exc:
            return Response({'error': list(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(new_password)
        user.save()
        return Response({'detail': 'Password has been reset successfully.'})
