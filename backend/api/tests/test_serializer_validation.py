"""
Tests for Task 1 serializer validation:
- ChallengeSerializer: date ordering, rep count and participant bounds
- ChallengeVideoSerializer: file extension and size limits
- VictoryReelSerializer: file extension and size limits
"""
from datetime import date, time
from unittest.mock import MagicMock
from django.test import SimpleTestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.exceptions import ValidationError

from api.serializers.challenge_serializers import ChallengeSerializer, VictoryReelSerializer
from api.serializers.video_serializer import ChallengeVideoSerializer


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_file(name, size_bytes=1024, content=b'x'):
    """Return a SimpleUploadedFile whose .size matches size_bytes."""
    f = SimpleUploadedFile(name, content * size_bytes)
    # SimpleUploadedFile.size == len(content), ensure it reflects size_bytes
    f.size = size_bytes
    return f


def _base_challenge_data(**overrides):
    data = {
        'title': 'Test Challenge',
        'description': 'A test',
        'challenge_type': 'Pushups',
        'scoring_type': 'Unbroken Streak',
        'start_date': date(2025, 1, 1),
        'end_date': date(2025, 1, 31),
        'start_time': time(6, 0),
        'end_time': time(18, 0),
        'difficulty': 'Intermediate',
        'reps_required': 100,
        'daily_reps_required': 10,
        'max_participants': 4,
    }
    data.update(overrides)
    return data


# ---------------------------------------------------------------------------
# ChallengeSerializer
# ---------------------------------------------------------------------------

class ChallengeSerializerValidationTest(SimpleTestCase):
    def _validate(self, **overrides):
        """Run .validate() on the serializer with the given data overrides."""
        data = _base_challenge_data(**overrides)
        s = ChallengeSerializer()
        return s.validate(data)

    def test_valid_data_passes(self):
        result = self._validate()
        self.assertEqual(result['title'], 'Test Challenge')

    def test_end_date_before_start_date_fails(self):
        with self.assertRaises(ValidationError) as ctx:
            self._validate(start_date=date(2025, 2, 1), end_date=date(2025, 1, 1))
        self.assertIn('end_date', ctx.exception.detail)

    def test_end_date_equal_to_start_date_passes(self):
        result = self._validate(start_date=date(2025, 1, 15), end_date=date(2025, 1, 15))
        self.assertIsNotNone(result)

    def test_reps_required_zero_fails(self):
        with self.assertRaises(ValidationError) as ctx:
            self._validate(reps_required=0)
        self.assertIn('reps_required', ctx.exception.detail)

    def test_reps_required_negative_fails(self):
        with self.assertRaises(ValidationError) as ctx:
            self._validate(reps_required=-5)
        self.assertIn('reps_required', ctx.exception.detail)

    def test_reps_required_none_passes(self):
        result = self._validate(reps_required=None)
        self.assertIsNotNone(result)

    def test_daily_reps_zero_fails(self):
        with self.assertRaises(ValidationError) as ctx:
            self._validate(daily_reps_required=0)
        self.assertIn('daily_reps_required', ctx.exception.detail)

    def test_daily_reps_none_passes(self):
        result = self._validate(daily_reps_required=None)
        self.assertIsNotNone(result)

    def test_max_participants_zero_fails(self):
        with self.assertRaises(ValidationError) as ctx:
            self._validate(max_participants=0)
        self.assertIn('max_participants', ctx.exception.detail)

    def test_max_participants_none_passes(self):
        result = self._validate(max_participants=None)
        self.assertIsNotNone(result)


# ---------------------------------------------------------------------------
# ChallengeVideoSerializer — video_file field
# ---------------------------------------------------------------------------

class ChallengeVideoSerializerValidationTest(SimpleTestCase):
    def _call_validate(self, filename, size_bytes=1024):
        f = _make_file(filename, size_bytes)
        s = ChallengeVideoSerializer()
        return s.validate_video_file(f)

    def test_mp4_accepted(self):
        result = self._call_validate('clip.mp4')
        self.assertEqual(result.name, 'clip.mp4')

    def test_mov_accepted(self):
        result = self._call_validate('clip.mov')
        self.assertIsNotNone(result)

    def test_avi_accepted(self):
        result = self._call_validate('clip.avi')
        self.assertIsNotNone(result)

    def test_mkv_accepted(self):
        result = self._call_validate('clip.mkv')
        self.assertIsNotNone(result)

    def test_exe_rejected(self):
        with self.assertRaises(ValidationError):
            self._call_validate('malware.exe')

    def test_txt_rejected(self):
        with self.assertRaises(ValidationError):
            self._call_validate('notes.txt')

    def test_uppercase_extension_accepted(self):
        result = self._call_validate('CLIP.MP4')
        self.assertIsNotNone(result)

    def test_file_over_500mb_rejected(self):
        over_limit = 501 * 1024 * 1024
        with self.assertRaises(ValidationError) as ctx:
            self._call_validate('big.mp4', size_bytes=over_limit)
        self.assertIn('500', str(ctx.exception.detail))

    def test_file_exactly_500mb_accepted(self):
        exactly = 500 * 1024 * 1024
        result = self._call_validate('max.mp4', size_bytes=exactly)
        self.assertIsNotNone(result)


# ---------------------------------------------------------------------------
# VictoryReelSerializer — video field
# ---------------------------------------------------------------------------

class VictoryReelSerializerValidationTest(SimpleTestCase):
    def _call_validate(self, filename, size_bytes=1024):
        f = _make_file(filename, size_bytes)
        mock_request = MagicMock()
        mock_request.user = MagicMock()
        s = VictoryReelSerializer(context={'request': mock_request})
        return s.validate_video(f)

    def test_mp4_accepted(self):
        result = self._call_validate('reel.mp4')
        self.assertIsNotNone(result)

    def test_mov_accepted(self):
        result = self._call_validate('reel.mov')
        self.assertIsNotNone(result)

    def test_pdf_rejected(self):
        with self.assertRaises(ValidationError):
            self._call_validate('document.pdf')

    def test_no_extension_rejected(self):
        with self.assertRaises(ValidationError):
            self._call_validate('noextension')

    def test_file_over_500mb_rejected(self):
        over_limit = 501 * 1024 * 1024
        with self.assertRaises(ValidationError):
            self._call_validate('huge.mp4', size_bytes=over_limit)

    def test_file_under_limit_accepted(self):
        result = self._call_validate('small.mp4', size_bytes=10 * 1024 * 1024)
        self.assertIsNotNone(result)
