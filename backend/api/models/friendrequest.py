from django.conf import settings
from django.db import models

class FriendRequest(models.Model):
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        related_name="sent_friend_requests", 
        on_delete=models.CASCADE,
        db_index=True,  # Added index
    )
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        related_name="received_friend_requests", 
        on_delete=models.CASCADE,
        db_index=True,  # Added index
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("accepted", "Accepted"),
            ("rejected", "Rejected"),
        ],
        default="pending",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("sender", "receiver")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["sender", "receiver"]),  # Multi-field index
        ]

    def __str__(self):
        return f"{self.sender.username} to {self.receiver.username} ({self.status})"



