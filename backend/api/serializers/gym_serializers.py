# api/serializers/gym_serializers.py

from rest_framework import serializers

from api.models.gym import Gym


class GymSerializer(serializers.ModelSerializer):
    owner = serializers.StringRelatedField(read_only=True)
    member_count = serializers.IntegerField(source='memberships.count', read_only=True)
    is_owner = serializers.SerializerMethodField()
    # member / coach / admin (api/coaching.py)
    my_role = serializers.SerializerMethodField()

    class Meta:
        model = Gym
        # invite_code is visible to members — anyone at the gym can invite a
        # gym-mate (growth loop). It is NOT exposed anywhere unauthenticated.
        fields = ['id', 'name', 'invite_code', 'owner', 'member_count',
                  'is_owner', 'my_role', 'created_at']
        read_only_fields = ['id', 'invite_code', 'owner', 'created_at']

    def get_my_role(self, obj):
        request = self.context.get('request')
        if not request:
            return None
        from api.coaching import gym_role
        return gym_role(request.user, obj.id)

    def get_is_owner(self, obj):
        request = self.context.get('request')
        return bool(request and request.user == obj.owner)
