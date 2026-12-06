# api/serializers/video_serializer.py

import json

from rest_framework import serializers
from api.models.challenge import VictoryReel

MAX_VIDEO_SIZE_BYTES = 500 * 1024 * 1024  # 500 MB
ALLOWED_VIDEO_EXTENSIONS = ('.mp4', '.mov', '.avi', '.mkv')


class VictoryReelUploadSerializer(serializers.ModelSerializer):
    """An athlete's own attempt as uploaded: the raw file plus processing
    state. Never used for other people's reels (VictoryReelSerializer)."""
    challenge = serializers.PrimaryKeyRelatedField(read_only=True)
    processed_url = serializers.SerializerMethodField()

    class Meta:
        model = VictoryReel
        fields = [
            'id', 'challenge', 'video_file', 'caption', 'detected_reps',
            'claimed_reps', 'rep_timestamps', 'share_with_gym', 'status', 'processed_file',
            'processed_url', 'created_at'
        ]
        read_only_fields = ['id', 'user', 'status', 'processed_file', 'processed_url', 'created_at']

    def get_processed_url(self, obj):
        request = self.context.get('request')
        if obj.processed_file and request:
            return request.build_absolute_uri(obj.processed_file.url)
        return None

    def validate_rep_timestamps(self, value):
        """Multipart uploads send this as a JSON string — parse and check it's
        a list of numbers (seconds since recording start, ascending)."""
        if value is None:
            return value
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                raise serializers.ValidationError(
                    'rep_timestamps must be a JSON array of numbers.'
                )
        if (not isinstance(value, list)
                or not all(isinstance(v, (int, float)) and not isinstance(v, bool)
                           for v in value)):
            raise serializers.ValidationError(
                'rep_timestamps must be an array of numbers (seconds).'
            )
        return value

    def validate_video_file(self, value):
        if not value.name.lower().endswith(ALLOWED_VIDEO_EXTENSIONS):
            raise serializers.ValidationError(
                f'Unsupported file type. Allowed: {", ".join(ALLOWED_VIDEO_EXTENSIONS)}'
            )
        if value.size > MAX_VIDEO_SIZE_BYTES:
            raise serializers.ValidationError(
                f'Video file too large. Maximum size is {MAX_VIDEO_SIZE_BYTES // (1024 * 1024)} MB.'
            )
        return value
