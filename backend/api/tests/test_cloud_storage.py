"""
Tests for Task 9: Cloud media storage (S3-compatible)
- Settings activate S3 backend when AWS_ACCESS_KEY_ID is set
- Settings fall back to local FileSystemStorage when AWS key is absent
- MEDIA_URL is set to the correct CDN / bucket URL when S3 is configured
- _save_processed_file uses local assignment for FileSystemStorage
- _save_processed_file uploads via storage.save() for cloud backends
"""
import os
import tempfile
from unittest.mock import MagicMock, patch, mock_open

from django.core.files.storage import FileSystemStorage
from django.test import TestCase, override_settings


class StorageBackendSelectionTest(TestCase):
    """settings.py selects the right storage class based on AWS_ACCESS_KEY_ID."""

    def _reload_storage_setting(self, env_vars):
        """Return what DEFAULT_FILE_STORAGE settings.py would produce for the given env."""
        import importlib
        import RepBattleBackend.settings as s

        original_env = {k: os.environ.get(k) for k in env_vars}
        try:
            for k, v in env_vars.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
            importlib.reload(s)
            return getattr(s, 'DEFAULT_FILE_STORAGE', 'django.core.files.storage.FileSystemStorage')
        finally:
            # Restore
            for k, orig in original_env.items():
                if orig is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = orig
            importlib.reload(s)

    def test_local_storage_when_no_aws_key(self):
        backend = self._reload_storage_setting({'AWS_ACCESS_KEY_ID': None})
        self.assertNotEqual(backend, 'storages.backends.s3boto3.S3Boto3Storage')

    def test_s3_storage_when_aws_key_set(self):
        backend = self._reload_storage_setting({
            'AWS_ACCESS_KEY_ID': 'AKIAIOSFODNN7EXAMPLE',
            'AWS_SECRET_ACCESS_KEY': 'wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY',
            'AWS_STORAGE_BUCKET_NAME': 'test-bucket',
        })
        self.assertEqual(backend, 'storages.backends.s3boto3.S3Boto3Storage')

    def test_media_url_uses_custom_domain_when_set(self):
        import importlib
        import RepBattleBackend.settings as s
        env = {
            'AWS_ACCESS_KEY_ID': 'AKIAIOSFODNN7EXAMPLE',
            'AWS_SECRET_ACCESS_KEY': 'secret',
            'AWS_STORAGE_BUCKET_NAME': 'test-bucket',
            'AWS_S3_CUSTOM_DOMAIN': 'media.victoryreels.app',
        }
        original_env = {k: os.environ.get(k) for k in env}
        try:
            for k, v in env.items():
                os.environ[k] = v
            importlib.reload(s)
            self.assertEqual(s.MEDIA_URL, 'https://media.victoryreels.app/')
        finally:
            for k, orig in original_env.items():
                if orig is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = orig
            importlib.reload(s)

    def test_media_url_uses_bucket_subdomain_when_no_custom_domain(self):
        import importlib
        import RepBattleBackend.settings as s
        env = {
            'AWS_ACCESS_KEY_ID': 'AKIAIOSFODNN7EXAMPLE',
            'AWS_SECRET_ACCESS_KEY': 'secret',
            'AWS_STORAGE_BUCKET_NAME': 'my-bucket',
            'AWS_S3_CUSTOM_DOMAIN': '',
            'AWS_S3_ENDPOINT_URL': '',
        }
        original_env = {k: os.environ.get(k) for k in env}
        try:
            for k, v in env.items():
                os.environ[k] = v
            importlib.reload(s)
            self.assertIn('my-bucket', s.MEDIA_URL)
            self.assertIn('s3.amazonaws.com', s.MEDIA_URL)
        finally:
            for k, orig in original_env.items():
                if orig is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = orig
            importlib.reload(s)

    def test_media_url_uses_endpoint_url_for_r2(self):
        import importlib
        import RepBattleBackend.settings as s
        env = {
            'AWS_ACCESS_KEY_ID': 'r2-key',
            'AWS_SECRET_ACCESS_KEY': 'r2-secret',
            'AWS_STORAGE_BUCKET_NAME': 'vr-media',
            'AWS_S3_ENDPOINT_URL': 'https://abc123.r2.cloudflarestorage.com',
            'AWS_S3_CUSTOM_DOMAIN': '',
        }
        original_env = {k: os.environ.get(k) for k in env}
        try:
            for k, v in env.items():
                os.environ[k] = v
            importlib.reload(s)
            self.assertIn('r2.cloudflarestorage.com', s.MEDIA_URL)
        finally:
            for k, orig in original_env.items():
                if orig is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = orig
            importlib.reload(s)


class SaveProcessedFileTest(TestCase):
    """_save_processed_file routes correctly for local vs. cloud storage."""

    def test_local_storage_sets_field_name_directly(self):
        from api.tasks import _save_processed_file

        video = MagicMock()
        video.processed_file = MagicMock()

        with patch('api.tasks._is_local_storage', return_value=True):
            _save_processed_file(video, 'processed_videos/out.mp4')

        self.assertEqual(video.processed_file.name, 'processed_videos/out.mp4')
        video.processed_file.save.assert_not_called()

    def test_cloud_storage_calls_field_save(self):
        from api.tasks import _save_processed_file

        video = MagicMock()
        video.processed_file = MagicMock()

        fake_file_data = b'fake processed video'
        m = mock_open(read_data=fake_file_data)

        with patch('api.tasks._is_local_storage', return_value=False), \
             patch('builtins.open', m), \
             patch('django.conf.settings.MEDIA_ROOT', '/media'):
            _save_processed_file(video, 'processed_videos/out.mp4')

        video.processed_file.save.assert_called_once()
        call_args = video.processed_file.save.call_args
        self.assertEqual(call_args[0][0], 'processed_videos/out.mp4')
        self.assertFalse(call_args[1].get('save', True))  # save=False

    def test_is_local_storage_true_for_filesystem(self):
        from api.tasks import _is_local_storage
        with override_settings(DEFAULT_FILE_STORAGE='django.core.files.storage.FileSystemStorage'):
            # Reinitialise default_storage for the override
            from django.core.files.storage import default_storage
            with patch('api.tasks.default_storage', FileSystemStorage()):
                self.assertTrue(_is_local_storage())

    def test_is_local_storage_false_for_mock_cloud(self):
        from api.tasks import _is_local_storage
        mock_cloud = MagicMock(spec=[])  # not a FileSystemStorage instance
        with patch('api.tasks.default_storage', mock_cloud):
            self.assertFalse(_is_local_storage())
