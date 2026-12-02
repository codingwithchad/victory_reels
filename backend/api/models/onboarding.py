from django.db import models
from .session import OnboardingSession


from django.core.exceptions import ValidationError

class OnboardingProfile(models.Model):
    session = models.OneToOneField(OnboardingSession, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    birthdate = models.DateField()
    username = models.CharField(max_length=150, unique=True, db_index=True)
    profile_picture = models.ImageField(upload_to='profile_pics/', null=True, blank=True)
    email = models.EmailField(unique=True, db_index=True)
    # NOTE: there is intentionally no password field. The password goes
    # straight from the finalize request into UserProfile (hashed) and is
    # never persisted on this temporary onboarding record.
    is_completed = models.BooleanField(default=False)

    class Meta:
        indexes = [
            models.Index(fields=["username"]),
            models.Index(fields=["email"]),
        ]

    def clean(self):
        if self.username.startswith("default_") or self.email.startswith("default_"):
            raise ValidationError("Default values for username and email cannot be used in production.")

