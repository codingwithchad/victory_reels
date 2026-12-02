"""
Tests for Task 7: Password reset / forgot password
- POST /api/auth/forgot-password/
- POST /api/auth/reset-password/
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.test import override_settings
from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from api.views.password_reset_views import _encode_uid, _decode_uid

User = get_user_model()


class ForgotPasswordViewTest(APITestCase):
    def setUp(self):
        cache.clear()  # auth throttle state is cached; isolate each test
        self.user = User.objects.create_user(
            username='alice', password='old-password', email='alice@example.com'
        )
        self.url = reverse('forgot-password')

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_sends_email_for_registered_address(self):
        from django.core import mail
        response = self.client.post(self.url, {'email': 'alice@example.com'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('alice@example.com', mail.outbox[0].to)
        self.assertIn('reset', mail.outbox[0].subject.lower())

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_no_email_for_unknown_address(self):
        from django.core import mail
        response = self.client.post(self.url, {'email': 'nobody@example.com'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 0)

    def test_returns_200_regardless_of_registration(self):
        """Must not leak whether an email is registered."""
        r1 = self.client.post(self.url, {'email': 'alice@example.com'})
        r2 = self.client.post(self.url, {'email': 'nobody@example.com'})
        self.assertEqual(r1.status_code, status.HTTP_200_OK)
        self.assertEqual(r2.status_code, status.HTTP_200_OK)
        self.assertEqual(r1.data['detail'], r2.data['detail'])

    def test_missing_email_returns_400(self):
        response = self.client.post(self.url, {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_email_is_case_insensitive(self):
        from django.core import mail
        response = self.client.post(self.url, {'email': 'ALICE@EXAMPLE.COM'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)


class ResetPasswordViewTest(APITestCase):
    def setUp(self):
        cache.clear()  # auth throttle state is cached; isolate each test
        self.user = User.objects.create_user(
            username='bob', password='old-password', email='bob@example.com'
        )
        self.url = reverse('reset-password')
        self.uid = _encode_uid(self.user.pk)
        generator = PasswordResetTokenGenerator()
        self.token = generator.make_token(self.user)

    def test_reset_with_valid_token(self):
        response = self.client.post(self.url, {
            'uid': self.uid,
            'token': self.token,
            'new_password': 'brand-new-pw-123',
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('brand-new-pw-123'))

    def test_reset_rejects_wrong_token(self):
        response = self.client.post(self.url, {
            'uid': self.uid,
            'token': 'not-a-real-token',
            'new_password': 'brand-new-pw-123',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reset_rejects_invalid_uid(self):
        response = self.client.post(self.url, {
            'uid': 'totally-invalid',
            'token': self.token,
            'new_password': 'brand-new-pw-123',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reset_rejects_short_password(self):
        response = self.client.post(self.url, {
            'uid': self.uid,
            'token': self.token,
            'new_password': 'short',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_reset_rejects_missing_fields(self):
        response = self.client.post(self.url, {'uid': self.uid})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_token_invalid_after_password_change(self):
        """Token must not be reusable after a successful reset."""
        self.client.post(self.url, {
            'uid': self.uid,
            'token': self.token,
            'new_password': 'first-new-password',
        })
        response = self.client.post(self.url, {
            'uid': self.uid,
            'token': self.token,
            'new_password': 'second-new-password',
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class UidHelperTest(APITestCase):
    def test_encode_decode_roundtrip(self):
        self.assertEqual(_decode_uid(_encode_uid('42')), '42')

    def test_decode_garbage_returns_none(self):
        self.assertIsNone(_decode_uid('!!!not-base64!!!'))
