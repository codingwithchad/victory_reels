"""
Tests for Task 16: Logging, monitoring & crash reporting.

Covers (all via source-code inspection — no DB or Sentry connection needed):
- onboarding_views.py: no print() calls, uses logging module
- log_formatters.py: JsonFormatter exists and formats records correctly
- settings.py: LOGGING dict configured, SENTRY_DSN env-var wiring, EXCEPTION_HANDLER set
- exception_handler.py: custom handler imports drf default handler, logs 4xx/5xx
- requirements.txt: sentry-sdk listed
- .env.example: SENTRY_DSN entry present
"""

import json
import logging
import re
from django.test import SimpleTestCase
from django.conf import settings
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]   # backend/
REPO_ROOT = BACKEND_ROOT.parent                       # repository root


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class OnboardingViewsLoggingTest(SimpleTestCase):
    """onboarding_views.py must use logging, not print()."""

    def setUp(self):
        self.src = _read(BACKEND_ROOT / "api" / "views" / "onboarding_views.py")

    def test_no_print_statements(self):
        prints = re.findall(r'\bprint\(', self.src)
        self.assertEqual(prints, [], "print() calls still present in onboarding_views.py")

    def test_imports_logging(self):
        self.assertIn("import logging", self.src)

    def test_has_logger_instance(self):
        self.assertIn("logging.getLogger", self.src)

    def test_does_not_log_onboarding_pii(self):
        """Emails/usernames must not be written to logs during registration."""
        self.assertNotIn("Before Update", self.src)
        self.assertNotIn("After Update", self.src)
        self.assertNotRegex(self.src, r"logger\.\w+\([^)]*email")


class JsonFormatterTest(SimpleTestCase):
    """log_formatters.py — JsonFormatter produces valid JSON with expected fields."""

    def _formatter_src(self):
        return _read(BACKEND_ROOT / "RepBattleBackend" / "log_formatters.py")

    def test_json_formatter_class_exists(self):
        self.assertIn("class JsonFormatter", self._formatter_src())

    def test_extends_logging_formatter(self):
        self.assertIn("logging.Formatter", self._formatter_src())

    def test_format_method_exists(self):
        self.assertIn("def format(", self._formatter_src())

    def test_emits_json(self):
        """JsonFormatter must produce parseable JSON for a real log record."""
        from RepBattleBackend.log_formatters import JsonFormatter
        formatter = JsonFormatter()
        record = logging.LogRecord(
            name="test.logger",
            level=logging.WARNING,
            pathname="test.py",
            lineno=1,
            msg="hello %s",
            args=("world",),
            exc_info=None,
        )
        output = formatter.format(record)
        data = json.loads(output)   # raises if not valid JSON
        self.assertEqual(data["level"], "WARNING")
        self.assertEqual(data["message"], "hello world")
        self.assertIn("logger", data)
        self.assertIn("time", data)

    def test_includes_extra_fields(self):
        """Extra fields attached to the record should appear in the JSON."""
        from RepBattleBackend.log_formatters import JsonFormatter
        formatter = JsonFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.ERROR,
            pathname="test.py",
            lineno=1,
            msg="error",
            args=(),
            exc_info=None,
        )
        record.status = 500
        record.path = "/api/challenges/"
        output = formatter.format(record)
        data = json.loads(output)
        self.assertEqual(data["status"], 500)
        self.assertEqual(data["path"], "/api/challenges/")


class SettingsLoggingTest(SimpleTestCase):
    """settings.py must define LOGGING and Sentry wiring."""

    def _src(self):
        return _read(BACKEND_ROOT / "RepBattleBackend" / "settings.py")

    def test_logging_dict_defined(self):
        self.assertIn("LOGGING", self._src())

    def test_rotating_file_handler_configured(self):
        self.assertIn("RotatingFileHandler", self._src())

    def test_json_formatter_referenced(self):
        self.assertIn("JsonFormatter", self._src())

    def test_sentry_dsn_env_var(self):
        self.assertIn("SENTRY_DSN", self._src())

    def test_sentry_conditionally_imported(self):
        self.assertIn("sentry_sdk", self._src())

    def test_django_integration(self):
        self.assertIn("DjangoIntegration", self._src())

    def test_exception_handler_configured(self):
        self.assertIn(
            "api.exception_handler.custom_exception_handler",
            self._src(),
        )

    def test_logging_config_has_api_logger(self):
        self.assertIn("'api'", self._src())

    def test_log_rotation_maxbytes(self):
        self.assertIn("maxBytes", self._src())

    def test_log_rotation_backup_count(self):
        self.assertIn("backupCount", self._src())

    def test_logging_key_in_settings(self):
        self.assertIn("LOGGING", dir(settings) or vars(settings))

    def test_rest_framework_exception_handler(self):
        self.assertIn(
            "EXCEPTION_HANDLER",
            settings.REST_FRAMEWORK,
        )


class ExceptionHandlerTest(SimpleTestCase):
    """api/exception_handler.py — correct structure."""

    def _src(self):
        return _read(BACKEND_ROOT / "api" / "exception_handler.py")

    def test_file_exists(self):
        self.assertTrue((BACKEND_ROOT / "api" / "exception_handler.py").exists())

    def test_imports_drf_exception_handler(self):
        self.assertIn("drf_exception_handler", self._src())

    def test_imports_logging(self):
        self.assertIn("import logging", self._src())

    def test_has_custom_exception_handler_function(self):
        self.assertIn("def custom_exception_handler", self._src())

    def test_calls_drf_handler(self):
        self.assertIn("drf_exception_handler(exc, context)", self._src())

    def test_logs_5xx(self):
        self.assertIn("logger.error", self._src())

    def test_logs_4xx(self):
        self.assertIn("logger.warning", self._src())

    def test_logs_status_code(self):
        self.assertIn("status_code", self._src())

    def test_logs_request_path(self):
        self.assertIn("request.path", self._src())

    def test_logs_request_method(self):
        self.assertIn("request.method", self._src())

    def test_returns_response(self):
        self.assertIn("return response", self._src())


class RequirementsTest(SimpleTestCase):
    """requirements.txt must include sentry-sdk."""

    def _src(self):
        return _read(BACKEND_ROOT / "requirements.txt")

    def test_sentry_sdk_listed(self):
        self.assertIn("sentry-sdk", self._src())

    def test_sentry_sdk_django_extra(self):
        self.assertIn("sentry-sdk[django]", self._src())


class EnvExampleTest(SimpleTestCase):
    """.env.example must document SENTRY_DSN."""

    def _src(self):
        return _read(REPO_ROOT / ".env.example")

    def test_sentry_dsn_documented(self):
        self.assertIn("SENTRY_DSN", self._src())

    def test_sentry_traces_sample_rate_documented(self):
        self.assertIn("SENTRY_TRACES_SAMPLE_RATE", self._src())
