from django.db import models
from rest_framework import serializers
from api.models.user.user import UserProfile
from api.models.friendrequest import FriendRequest

class UserProfileSerializer(serializers.ModelSerializer):
    number_of_friends = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = ['id', 'username', 'first_name', 'last_name', 'bio', 'profile_picture', 'number_of_friends']
        read_only_fields = ['date_of_birth', 'username']  # Prevent updates to these fields
        

    def get_number_of_friends(self, obj):
        # Count accepted friend requests where the user is either the sender or receiver
        return FriendRequest.objects.filter(
            (models.Q(sender=obj) | models.Q(receiver=obj)) & models.Q(status='accepted')
        ).count()
