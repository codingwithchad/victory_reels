from django.db import models
from django.conf import settings
from django.utils import timezone
import uuid

class Challenge(models.Model):
    PUSHUPS = 'Pushups'
    SQUATS = 'Squats'
    PLANK = 'Plank'
    CHALLENGE_TYPE_CHOICES = [
        (PUSHUPS, 'Pushups'),
        (SQUATS, 'Squats'),
        (PLANK, 'Plank'),
    ]

    MAX_PARTICIPANTS_LIMIT = 4

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    challenge_type = models.CharField(max_length=10, choices=CHALLENGE_TYPE_CHOICES)
    reps_required = models.PositiveIntegerField(null=True, blank=True)
    daily_reps_required = models.PositiveIntegerField(null=True, blank=True)
    scoring_type = models.CharField(max_length=255, blank=True, default='Daily Reps')
    start_date = models.DateField()
    end_date = models.DateField()
    start_time = models.TimeField(default='00:00:00')
    end_time = models.TimeField(default='23:59:59')
    duration = models.PositiveIntegerField(null=True, blank=True)
    # Recording window (seconds) for a single Victory Reel attempt, set by the
    # challenge creator. Distinct from `duration`, which the app uses as days.
    attempt_seconds = models.PositiveIntegerField(default=20)
    difficulty = models.CharField(max_length=255, blank=True, default='Medium')
    image = models.ImageField(upload_to="challenges/", null=True, blank=True)
    max_participants = models.PositiveIntegerField(default=1)
    # The gym this challenge belongs to: only its members can find and join
    # it. Null = a personal/friends challenge (no gym).
    gym = models.ForeignKey(
        'api.Gym', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='challenges',
    )
    # Set by the creator (the coach): lets athletes share their reels with the
    # whole gym. Off by default; each athlete still opts in per reel
    # (VictoryReel.share_with_gym). Rules live in api/views/visibility.py.
    open_to_gym = models.BooleanField(default=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)    

    class Meta:
        ordering = ['start_date']

    def is_active(self):
        now = timezone.now()
        return (
            self.start_date <= now.date() <= self.end_date
            and self.start_time <= now.time() <= self.end_time
        )

    def __str__(self):
        return self.title

class ChallengeParticipant(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE)
    joined_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.challenge.title}"

class ChallengeFeed(models.Model):
    """
    Represents user posts in a challenge feed, including Victory Reels.
    """
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    caption = models.TextField()
    image = models.ImageField(upload_to="feed/", null=True, blank=True)
    video = models.FileField(upload_to="feed_videos/", null=True, blank=True)  # Added video support
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} in {self.challenge.title}"


class VictoryReelQuerySet(models.QuerySet):
    def posted(self):
        """Reels that finished processing: the only ones feeds, unlocks,
        scores and stats count. Uploads still processing (or failed) are
        visible only to their owner, through the upload status endpoints."""
        return self.filter(status=VictoryReel.STATUS_PROCESSED)


class VictoryReel(models.Model):
    """
    One attempt at a challenge, from upload to the feed. A single row moves
    through `status`: UPLOADED -> PROCESSING -> PROCESSED (posted) or FAILED.
    """
    STATUS_UPLOADED = 'UPLOADED'
    STATUS_PROCESSING = 'PROCESSING'
    STATUS_PROCESSED = 'PROCESSED'
    STATUS_FAILED = 'FAILED'
    STATUS_CHOICES = [
        (STATUS_UPLOADED, 'Uploaded'),
        (STATUS_PROCESSING, 'Processing'),
        (STATUS_PROCESSED, 'Processed'),
        (STATUS_FAILED, 'Failed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name="victory_reels")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    # The upload as the phone sent it, and the transcoded copy the feed plays.
    video_file = models.FileField(upload_to='victory_reels/')
    processed_file = models.FileField(upload_to='processed_videos/', blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_UPLOADED)
    caption = models.CharField(max_length=255, blank=True, null=True)
    # On-device auto count: reps for Pushups/Squats, hold seconds for Plank.
    detected_reps = models.PositiveIntegerField(null=True, blank=True)
    # Athlete's own count, entered before upload (prefilled from detected_reps
    # but editable). Judges compare both against the video.
    claimed_reps = models.PositiveIntegerField(null=True, blank=True)
    # Seconds (since recording start) each rep completed, e.g. [2.1, 4.3, 6.0].
    # Lets the player animate the count ticking up in sync with playback.
    rep_timestamps = models.JSONField(null=True, blank=True)
    # The athlete's opt-in to show this reel to the whole gym. Only takes
    # effect when the challenge is open_to_gym (see api/views/visibility.py).
    share_with_gym = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = VictoryReelQuerySet.as_manager()

    def __str__(self):
        return f"{self.user.username}'s Victory Reel for {self.challenge.title}"


class FeedVisibility(models.Model):
    """
    Tracks whether a user has posted in the challenge feed (or uploaded a Victory Reel).
    """
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    has_posted = models.BooleanField(default=False)  # True if the user has posted

    def __str__(self):
        return f"{self.user.username}'s visibility in {self.challenge.title} feed"

class RepLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='rep_logs',
    )
    challenge = models.ForeignKey(
        'Challenge', on_delete=models.CASCADE, related_name='rep_logs',
    )
    reps_completed = models.PositiveIntegerField()
    logged_at = models.DateField()
    notes = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-logged_at']
        # One log entry per user per day per challenge
        unique_together = ('user', 'challenge', 'logged_at')

    def __str__(self):
        return (f"{self.user.username} — {self.reps_completed} reps "
                f"on {self.logged_at} ({self.challenge.title})")


class ChallengeInvite(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_ACCEPTED = 'accepted'
    STATUS_DECLINED = 'declined'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_ACCEPTED, 'Accepted'),
        (STATUS_DECLINED, 'Declined'),
    ]

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_challenge_invites',
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_challenge_invites',
    )
    challenge = models.ForeignKey(
        Challenge,
        on_delete=models.CASCADE,
        related_name='invites',
    )
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('recipient', 'challenge')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.sender} → {self.recipient} for {self.challenge.title} [{self.status}]"


class Accomplishment(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.description[:30]} ({self.challenge.title})"
