from rest_framework import serializers
from api.models import Friendship

class FriendshipSerializer(serializers.ModelSerializer):
    friend = serializers.SerializerMethodField()

    class Meta:
        model = Friendship
        fields = ['id', 'friend', 'created_at']

    def get_friend(self, obj):
        # Determine which user is the friend of the current user
        request_user = self.context['request'].user
        return obj.user2.username if obj.user1 == request_user else obj.user1.username
