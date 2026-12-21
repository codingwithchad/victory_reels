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

    # Kept small while the app runs on one machine; the code is written to
    # scale past it (bulk queries, pagination), so raising it is a setting.
    MAX_PARTICIPANTS_LIMIT = 12

    # Rep counting thresholds (degrees), mirrored in the app's
    # exercise_tracker.dart. A rep counts when the joint angle drops below
    # the depth angle and then rises above the lockout angle.
    DEFAULT_DEPTH_ANGLES = {PUSHUPS: 95, SQUATS: 110}
    LOCKOUT_ANGLES = {PUSHUPS: 155, SQUATS: 160}
    # What a coach may set: strict enough to be hard, but always far enough
    # below lockout that the counter can tell down from up.
    DEPTH_ANGLE_RANGES = {PUSHUPS: (60, 140), SQUATS: (60, 145)}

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
    # Depth standard set by the coach: the joint angle (degrees) the athlete
    # must get below for a rep to count. Pushups: elbow; squats: knee. Null
    # means the app's default for the movement (DEFAULT_DEPTH_ANGLES). Plank
    # has no depth, so it stays null.
    depth_angle = models.PositiveSmallIntegerField(null=True, blank=True)
    # Who set it up (a gym coach or admin). Not necessarily who runs it.
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    # The coaches running it: they see every attempt, unlocked, and share one
    # review list. Chosen from the gym's coaches and admins. Taking part as an
    # athlete is separate (ChallengeParticipant) and optional.
    coaches = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name='coached_challenges', blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)    

    class Meta:
        ordering = ['start_date']

    def is_active(self):
        now = timezone.localtime()
        return (
            self.start_date <= now.date() <= self.end_date
            and self.start_time <= now.time() <= self.end_time
        )

    @property
    def effective_depth_angle(self):
        """The depth the counter uses: the coach's setting or the default."""
        if self.depth_angle is not None:
            return self.depth_angle
        return self.DEFAULT_DEPTH_ANGLES.get(self.challenge_type)

    def movements(self):
        """The movements in this challenge. One today; a list so demo videos
        (one per movement) keep working when challenges get several."""
        return [self.challenge_type]

    def __str__(self):
        return self.title


class ChallengeDemo(models.Model):
    """The coach's demonstration of a movement: a video they recorded or
    uploaded, or a link (e.g. YouTube). One per challenge per movement;
    athletes can watch it every day before they record."""
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name='demos')
    movement = models.CharField(max_length=10, choices=Challenge.CHALLENGE_TYPE_CHOICES)
    video_file = models.FileField(upload_to='demo_videos/', null=True, blank=True)
    video_url = models.URLField(max_length=500, blank=True, default='')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['challenge', 'movement'], name='one_demo_per_movement'),
        ]

    def __str__(self):
        return f"{self.movement} demo for {self.challenge.title}"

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
    # The coach's ruling after watching the video: the count that stands.
    # Null until reviewed. See api/views/review_views.py.
    verified_reps = models.PositiveIntegerField(null=True, blank=True)
    review_note = models.CharField(max_length=255, blank=True, default='')
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='reviewed_reels',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = VictoryReelQuerySet.as_manager()

    class Meta:
        indexes = [
            # Feeds, unlocks and the coach review list all ask for one
            # challenge's posted reels in time order.
            models.Index(fields=['challenge', 'status', 'created_at'],
                         name='reel_challenge_status_time'),
        ]

    @property
    def counts_disagree(self):
        """The athlete's count and the auto count differ (including when the
        counter saw nothing). Reels with no claimed count can't disagree."""
        return self.claimed_reps is not None and self.claimed_reps != self.detected_reps

    @property
    def is_reviewed(self):
        return self.reviewed_at is not None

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
