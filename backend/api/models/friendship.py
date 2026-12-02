from django.conf import settings
from django.db import models

class Friendship(models.Model):
    user1 = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        related_name="friend_set_1", 
        on_delete=models.CASCADE,
        db_index=True,  # Added index
    )
    user2 = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        related_name="friend_set_2", 
        on_delete=models.CASCADE,
        db_index=True,  # Added index
    )
    created_at = models.DateTimeField(auto_now_add=True)
    deleted_at = models.DateTimeField(null=True, blank=True)  # Track deletion time


    class Meta:
        unique_together = ("user1", "user2")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user1", "user2"]),  # Multi-field index
        ]

    def __str__(self):
        return f"{self.user1.username} & {self.user2.username}"