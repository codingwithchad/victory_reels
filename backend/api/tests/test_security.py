from unittest import mock
"""
Tests for Task 1 security changes:
- SECRET_KEY / DEBUG / ALLOWED_HOSTS read from environment
- Production RuntimeError when default SECRET_KEY is used
- corsheaders in INSTALLED_APPS and MIDDLEWARE
- Auth rate throttle applied to token and onboarding-init endpoints
"""
import os
from unittest.mock import patch
from django.test import SimpleTestCase, override_settings
from django.conf import settings
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.cache import cache
from api.throttles import AuthRateThrottle


# ---------------------------------------------------------------------------
# Settings structure
# ---------------------------------------------------------------------------

class SettingsSecurityTest(SimpleTestCase):
    def test_secret_key_not_hardcoded_insecure_value(self):
        """The old hardcoded insecure key must not be the live SECRET_KEY."""
        # The original startproject key was committed early on; it has been
        # scrubbed from history. Any 'django-insecure-' key other than the
        # explicit dev-only default means a generated key leaked into config.
        self.assertFalse(
            settings.SECRET_KEY.startswith('django-insecure-')
            and settings.SECRET_KEY != 'django-insecure-dev-only-do-not-use-in-production'
        )

    def test_secret_key_env_override(self):
        """SECRET_KEY is read from the SECRET_KEY environment variable."""
        with patch.dict(os.environ, {'SECRET_KEY': 'env-provided-key-xyz'}):
            from importlib import import_module, reload
            import RepBattleBackend.settings as s
            reload(s)
            self.assertEqual(s.SECRET_KEY, 'env-provided-key-xyz')
            # Restore to test-settings value so other tests aren't affected
            reload(s)

    def test_production_raises_with_default_secret_key(self):
        """RuntimeError raised when DEBUG=False and SECRET_KEY is the dev default."""
        dev_default = 'django-insecure-dev-only-do-not-use-in-production'
        with patch.dict(os.environ, {'SECRET_KEY': dev_default, 'DJANGO_DEBUG': 'False'}):
            from importlib import reload
            import RepBattleBackend.settings as s
            with self.assertRaises(RuntimeError):
                reload(s)
            # Reload again to restore test state
            patch.dict(os.environ, {'SECRET_KEY': 'test-secret-key-not-for-production',
                                     'DJANGO_DEBUG': 'True'}).__enter__()
            reload(s)

    def test_debug_reads_from_env(self):
        """DJANGO_DEBUG=True makes DEBUG True; DJANGO_DEBUG=False makes it False."""
        with patch.dict(os.environ, {'DJANGO_DEBUG': 'True',
                                     'SECRET_KEY': 'any-key-for-test'}):
            from importlib import reload
            import RepBattleBackend.settings as s
            reload(s)
            self.assertTrue(s.DEBUG)

        with patch.dict(os.environ, {'DJANGO_DEBUG': 'False',
                                     'SECRET_KEY': 'any-key-for-test'}):
            reload(s)
            self.assertFalse(s.DEBUG)

        # Restore
        with patch.dict(os.environ, {'DJANGO_DEBUG': 'True',
                                     'SECRET_KEY': 'test-secret-key-not-for-production'}):
            reload(s)

    def test_allowed_hosts_reads_from_env(self):
        """DJANGO_ALLOWED_HOSTS env var is split into the ALLOWED_HOSTS list."""
        with patch.dict(os.environ, {'DJANGO_ALLOWED_HOSTS': 'api.example.com,example.com',
                                     'SECRET_KEY': 'any-key-for-test',
                                     'DJANGO_DEBUG': 'True'}):
            from importlib import reload
            import RepBattleBackend.settings as s
            reload(s)
            self.assertIn('api.example.com', s.ALLOWED_HOSTS)
            self.assertIn('example.com', s.ALLOWED_HOSTS)

        # Restore
        with patch.dict(os.environ, {'SECRET_KEY': 'test-secret-key-not-for-production',
                                     'DJANGO_DEBUG': 'True'}):
            reload(s)


class CorsSettingsTest(SimpleTestCase):
    def test_corsheaders_in_installed_apps(self):
        self.assertIn('corsheaders', settings.INSTALLED_APPS)

    def test_cors_middleware_before_common_middleware(self):
        middleware = list(settings.MIDDLEWARE)
        cors_idx = middleware.index('corsheaders.middleware.CorsMiddleware')
        common_idx = middleware.index('django.middleware.common.CommonMiddleware')
        self.assertLess(cors_idx, common_idx,
                        'CorsMiddleware must come before CommonMiddleware')


# ---------------------------------------------------------------------------
# Database engine
# ---------------------------------------------------------------------------

class DatabaseSettingsTest(SimpleTestCase):
    def test_postgres_engine_configured(self):
        """Production settings must use PostgreSQL, not SQLite."""
        from importlib import reload
        import RepBattleBackend.settings as prod_settings
        # Read the production engine directly (not the test override)
        with patch.dict(os.environ, {'SECRET_KEY': 'any-key',
                                     'DJANGO_DEBUG': 'True'}):
            reload(prod_settings)
            engine = prod_settings.DATABASES['default']['ENGINE']
        self.assertEqual(engine, 'django.db.backends.postgresql')
        # Restore
        with patch.dict(os.environ, {'SECRET_KEY': 'test-secret-key-not-for-production',
                                     'DJANGO_DEBUG': 'True'}):
            reload(prod_settings)

    def test_db_config_reads_env_vars(self):
        """DB_NAME / DB_USER / DB_HOST env vars are used for the DB connection."""
        env = {
            'SECRET_KEY': 'any-key',
            'DJANGO_DEBUG': 'True',
            'DB_NAME': 'mydb',
            'DB_USER': 'myuser',
            'DB_HOST': 'db.internal',
            'DB_PORT': '5433',
        }
        with patch.dict(os.environ, env):
            from importlib import reload
            import RepBattleBackend.settings as s
            reload(s)
            db = s.DATABASES['default']
            self.assertEqual(db['NAME'], 'mydb')
            self.assertEqual(db['USER'], 'myuser')
            self.assertEqual(db['HOST'], 'db.internal')
            self.assertEqual(db['PORT'], '5433')
        # Restore
        with patch.dict(os.environ, {'SECRET_KEY': 'test-secret-key-not-for-production',
                                     'DJANGO_DEBUG': 'True'}):
            reload(s)


# ---------------------------------------------------------------------------
# Auth throttle — structural
# ---------------------------------------------------------------------------

class AuthThrottleStructureTest(SimpleTestCase):
    def test_token_view_has_auth_throttle(self):
        from api.views.auth_view import CustomTokenObtainPairView
        from api.throttles import AuthRateThrottle
        self.assertIn(AuthRateThrottle, CustomTokenObtainPairView.throttle_classes)

    def test_onboarding_init_has_auth_throttle(self):
        from api.views.session_views import InitializeSessionView
        from api.throttles import AuthRateThrottle
        self.assertIn(AuthRateThrottle, InitializeSessionView.throttle_classes)

    def test_auth_throttle_scope_is_auth(self):
        from api.throttles import AuthRateThrottle
        self.assertEqual(AuthRateThrottle.scope, 'auth')

    def test_auth_rate_configured_in_rest_framework(self):
        self.assertIn('auth', settings.REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'])


# ---------------------------------------------------------------------------
# Auth throttle — functional (rate limiting kicks in after 10 requests/min)
# ---------------------------------------------------------------------------

# DRF reads DEFAULT_THROTTLE_RATES once at import time, so override_settings
# has no effect on it — patch the throttle class directly instead.
@mock.patch.object(
    AuthRateThrottle, 'THROTTLE_RATES',
    {**settings.REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'], 'auth': '3/minute'},
)
class AuthThrottleFunctionalTest(APITestCase):
    def setUp(self):
        cache.clear()

    def test_login_throttled_after_limit(self):
        """After exceeding the auth rate limit, the endpoint returns 429."""
        url = reverse('token_obtain_pair')
        payload = {'username': 'nobody', 'password': 'wrong'}
        responses = [self.client.post(url, payload) for _ in range(4)]
        status_codes = [r.status_code for r in responses]
        # At least one response must be 429 (Too Many Requests)
        self.assertIn(429, status_codes)
