"""
Test settings — overrides production DB with SQLite so tests run without a
Postgres instance. Use with:
    python manage.py test --settings=RepBattleBackend.settings_test
"""
import os
os.environ.setdefault('SECRET_KEY', 'test-secret-key-not-for-production')
os.environ.setdefault('DJANGO_DEBUG', 'True')

from RepBattleBackend.settings import *  # noqa: F401, F403

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'test_db.sqlite3',  # noqa: F405
    }
}

# Use simple in-memory cache so throttle tests are isolated
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}

# Silence email output in tests
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

# Always use local file storage in tests — never hit real S3
STORAGES = {
    **STORAGES,  # noqa: F405
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
}
# Clear any AWS env vars that might bleed in from the shell
import os as _os
for _k in ('AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', 'AWS_STORAGE_BUCKET_NAME',
           'AWS_S3_ENDPOINT_URL', 'AWS_S3_CUSTOM_DOMAIN'):
    _os.environ.pop(_k, None)

# Throttle counters are keyed by user id or address and live for the whole
# test process, while ids repeat from test to test. With the real rates, a
# long run can use up the 1000/day or 100/day budget and an unrelated test
# then gets a 429. Tests that are about throttling set their own low rate
# (see api/tests/test_security.py).
REST_FRAMEWORK = {
    **REST_FRAMEWORK,  # noqa: F405
    'DEFAULT_THROTTLE_RATES': {
        **REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'],  # noqa: F405
        'user': '1000000/day',
        'anon': '1000000/day',
    },
}
