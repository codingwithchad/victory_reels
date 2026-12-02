"""
Tests for Task 11: Production backend deployment.

Covers:
- GET /health/ returns 200 with {"status": "ok"} (no auth required)
- STATIC_ROOT is configured in settings
- Dockerfile and docker-compose contain required services/directives
- Nginx config exists and references upstream blocks
"""

import os
import json
from pathlib import Path
from django.test import SimpleTestCase, TestCase
from django.conf import settings
from django.urls import reverse, resolve


# ---------------------------------------------------------------------------
# Health check endpoint
# ---------------------------------------------------------------------------

class HealthCheckViewTest(TestCase):
    def test_health_returns_200(self):
        response = self.client.get('/health/')
        self.assertEqual(response.status_code, 200)

    def test_health_returns_json_status_ok(self):
        response = self.client.get('/health/')
        data = json.loads(response.content)
        self.assertEqual(data, {"status": "ok"})

    def test_health_requires_no_authentication(self):
        """Health endpoint must be publicly accessible for load-balancer probes."""
        # client has no auth headers — still expect 200
        response = self.client.get('/health/')
        self.assertNotEqual(response.status_code, 401)
        self.assertNotEqual(response.status_code, 403)

    def test_health_url_resolves(self):
        resolver = resolve('/health/')
        self.assertEqual(resolver.url_name, 'health-check')


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

class DeploymentSettingsTest(SimpleTestCase):
    def test_static_root_configured(self):
        """STATIC_ROOT must be set so collectstatic works during Docker build."""
        self.assertTrue(
            hasattr(settings, 'STATIC_ROOT') and settings.STATIC_ROOT,
            "STATIC_ROOT must be configured for production collectstatic.",
        )

    def test_static_root_is_absolute_path(self):
        self.assertTrue(
            Path(settings.STATIC_ROOT).is_absolute(),
            "STATIC_ROOT should be an absolute path.",
        )


# ---------------------------------------------------------------------------
# Dockerfile presence and content
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[3]  # repository root


class DjangoDockerfileTest(SimpleTestCase):
    dockerfile = REPO_ROOT / 'backend' / 'Dockerfile'

    def test_dockerfile_exists(self):
        self.assertTrue(self.dockerfile.exists(), "backend/Dockerfile is missing.")

    def test_dockerfile_uses_gunicorn(self):
        content = self.dockerfile.read_text()
        self.assertIn('gunicorn', content)

    def test_dockerfile_runs_collectstatic(self):
        content = self.dockerfile.read_text()
        self.assertIn('collectstatic', content)

    def test_dockerfile_exposes_8000(self):
        content = self.dockerfile.read_text()
        self.assertIn('EXPOSE 8000', content)


class VideoProcessorDockerfileTest(SimpleTestCase):
    dockerfile = REPO_ROOT / 'video-processor' / 'Dockerfile'

    def test_dockerfile_exists(self):
        self.assertTrue(self.dockerfile.exists(), "video-processor/Dockerfile is missing.")

    def test_dockerfile_installs_ffmpeg(self):
        content = self.dockerfile.read_text()
        self.assertIn('ffmpeg', content)

    def test_dockerfile_exposes_8000(self):
        content = self.dockerfile.read_text()
        self.assertIn('EXPOSE 8000', content)


# ---------------------------------------------------------------------------
# docker-compose.yml
# ---------------------------------------------------------------------------

class DockerComposeTest(SimpleTestCase):
    compose_file = REPO_ROOT / 'docker-compose.yml'

    def _content(self):
        return self.compose_file.read_text()

    def test_compose_file_exists(self):
        self.assertTrue(self.compose_file.exists(), "docker-compose.yml is missing.")

    def test_compose_has_nginx_service(self):
        self.assertIn('nginx:', self._content())

    def test_compose_has_celery_service(self):
        self.assertIn('celery:', self._content())

    def test_compose_has_certbot_service(self):
        self.assertIn('certbot:', self._content())

    def test_compose_has_postgres_service(self):
        self.assertIn('postgres:', self._content())

    def test_compose_has_redis_service(self):
        self.assertIn('redis:', self._content())

    def test_compose_nginx_exposes_443(self):
        self.assertIn('443:443', self._content())

    def test_compose_celery_uses_correct_command(self):
        self.assertIn('celery -A RepBattleBackend worker', self._content())


# ---------------------------------------------------------------------------
# Nginx config
# ---------------------------------------------------------------------------

class NginxConfigTest(SimpleTestCase):
    nginx_conf = REPO_ROOT / 'nginx' / 'nginx.conf'

    def _content(self):
        return self.nginx_conf.read_text()

    def test_nginx_conf_exists(self):
        self.assertTrue(self.nginx_conf.exists(), "nginx/nginx.conf is missing.")

    def test_nginx_has_upstream_block(self):
        self.assertIn('upstream', self._content())

    def test_nginx_redirects_http_to_https(self):
        content = self._content()
        self.assertIn('listen 80', content)
        self.assertIn('return 301 https://', content)

    def test_nginx_has_ssl_config(self):
        content = self._content()
        self.assertIn('listen 443 ssl', content)
        self.assertIn('ssl_certificate', content)

    def test_nginx_has_acme_challenge_location(self):
        self.assertIn('.well-known/acme-challenge', self._content())

    def test_nginx_sets_client_max_body_size(self):
        self.assertIn('client_max_body_size', self._content())
