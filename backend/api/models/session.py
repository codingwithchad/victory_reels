from django.db import models
import uuid
from django.contrib.auth.models import AbstractUser

class OnboardingSession(models.Model):
    session_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.session_id)
