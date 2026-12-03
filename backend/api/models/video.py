# api/models/video.py

from django.db import models
import uuid
from django.conf import settings

class ChallengeVideo(models.Model):
    STATUS_UPLOADED   = 'UPLOADED'
    STATUS_PROCESSING = 'PROCESSING'
    STATUS_PROCESSED  = 'PROCESSED'
    STATUS_FAILED     = 'FAILED'

    STATUS_CHOICES = [
        (STATUS_UPLOADED,   'Uploaded'),
        (STATUS_PROCESSING, 'Processing'),
        (STATUS_PROCESSED,  'Processed'),
        (STATUS_FAILED,     'Failed'),
    ]

    id             = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    challenge      = models.ForeignKey('api.Challenge', on_delete=models.CASCADE, related_name='videos')
    user           = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    video_file     = models.FileField(upload_to='victory_reels/')
    caption        = models.CharField(max_length=255, blank=True, null=True)
    # On-device auto count: reps for Pushups/Squats, hold seconds for Plank.
    detected_reps  = models.PositiveIntegerField(null=True, blank=True)
    # Athlete's own count, entered before upload (prefilled from detected_reps
    # but editable). Judges compare both against the video.
    claimed_reps   = models.PositiveIntegerField(null=True, blank=True)
    # Seconds (since recording start) each rep completed, e.g. [2.1, 4.3, 6.0].
    # Lets the player animate the count ticking up in sync with playback.
    rep_timestamps = models.JSONField(null=True, blank=True)
    # Athlete's opt-in to share with the gym; copied onto the VictoryReel.
    share_with_gym = models.BooleanField(default=False)
    created_at     = models.DateTimeField(auto_now_add=True)

    # ← new fields
    processed_file = models.FileField(upload_to='processed_videos/', blank=True, null=True)
    status         = models.CharField(
                        max_length=10,
                        choices=STATUS_CHOICES,
                        default=STATUS_UPLOADED
                    )

    def __str__(self):
        return f"{self.user.username} - {self.challenge}"
