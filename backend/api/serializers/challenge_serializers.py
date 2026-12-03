from rest_framework import serializers
from api.models.challenge import (
    Challenge,
    ChallengeParticipant,
    ChallengeInvite,
    RepLog,
    ChallengeFeed,
    VictoryReel,
    Accomplishment
)


class ChallengeSerializer(serializers.ModelSerializer):
    created_by = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Challenge
        fields = '__all__'

    def validate_challenge_type(self, value):
        from api.models.challenge import Challenge as ChallengeModel
        valid = [c[0] for c in ChallengeModel.CHALLENGE_TYPE_CHOICES]
        if value not in valid:
            raise serializers.ValidationError(
                f'Invalid challenge type. Must be one of: {", ".join(valid)}'
            )
        return value

    def validate_gym(self, value):
        """Only gym members can create a challenge at that gym."""
        if value is None:
            return value
        from api.models.gym import GymMembership
        request = self.context.get('request')
        if request and not GymMembership.objects.filter(
            gym=value, user=request.user
        ).exists():
            raise serializers.ValidationError(
                'You must be a member of this gym to create a challenge there.'
            )
        return value

    def validate(self, data):
        if data.get('open_to_gym') and not data.get('gym'):
            raise serializers.ValidationError(
                {'open_to_gym': 'Only a gym challenge can be opened to the gym.'}
            )

        start_date = data.get('start_date')
        end_date = data.get('end_date')
        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError({'end_date': 'end_date must be on or after start_date.'})

        reps = data.get('reps_required')
        if reps is not None and reps <= 0:
            raise serializers.ValidationError({'reps_required': 'reps_required must be greater than 0.'})

        daily_reps = data.get('daily_reps_required')
        if daily_reps is not None and daily_reps <= 0:
            raise serializers.ValidationError({'daily_reps_required': 'daily_reps_required must be greater than 0.'})

        max_p = data.get('max_participants')
        if max_p is not None:
            if max_p <= 0:
                raise serializers.ValidationError({'max_participants': 'max_participants must be greater than 0.'})
            from api.models.challenge import Challenge as ChallengeModel
            if max_p > ChallengeModel.MAX_PARTICIPANTS_LIMIT:
                raise serializers.ValidationError(
                    {'max_participants': f'max_participants cannot exceed {ChallengeModel.MAX_PARTICIPANTS_LIMIT}.'}
                )

        return data


class ChallengeDetailSerializer(serializers.ModelSerializer):
    participants_count = serializers.IntegerField(source='challengeparticipant_set.count', read_only=True)
    is_active = serializers.SerializerMethodField()
    is_participant = serializers.SerializerMethodField()  # NEW field
    victory_reels = serializers.SerializerMethodField()

    class Meta:
        model = Challenge
        fields = [
            'id', 'title', 'description', 'challenge_type', 'reps_required',
            'daily_reps_required', 'scoring_type', 'start_date', 'end_date',
            'start_time', 'end_time', 'duration', 'attempt_seconds', 'difficulty', 'image',
            'max_participants', 'gym', 'open_to_gym', 'created_by', 'created_at', 'is_active',
            'participants_count', 'is_participant', 'victory_reels'
        ]

    def get_is_active(self, obj):
        return obj.is_active()

    def get_victory_reels(self, obj):
        # Same rule as the reels endpoint: only reels this user may receive,
        # with post-to-unlock applied by VictoryReelSerializer.
        from api.views.visibility import viewable_reels_q
        request = self.context.get('request')
        if request is None:
            return []
        victory_reels = (
            obj.victory_reels.filter(viewable_reels_q(request.user))
            .distinct()
            .select_related('user', 'challenge')
            .order_by('-created_at')
        )
        return VictoryReelSerializer(victory_reels, many=True, context=self.context).data

    def get_is_participant(self, obj):
        # The request is automatically included in the serializer context by DRF generic views.
        request = self.context.get('request', None)
        if request is None or not request.user.is_authenticated:
            return False
        # Check if the current user has a ChallengeParticipant record for this challenge.
        return obj.challengeparticipant_set.filter(user=request.user).exists()



class ChallengeFeedSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)
    video = serializers.FileField(required=False)  # Include video support for ChallengeFeed posts

    class Meta:
        model = ChallengeFeed
        fields = ['id', 'challenge', 'user', 'caption', 'image', 'video', 'created_at']


class ChallengeParticipantSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = ChallengeParticipant
        fields = ['id', 'user', 'challenge', 'joined_at']


class VictoryReelSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)
    is_locked = serializers.SerializerMethodField()

    class Meta:
       model = VictoryReel
       fields = ['id', 'challenge', 'user', 'video', 'caption', 'detected_reps', 'claimed_reps', 'rep_timestamps', 'share_with_gym', 'created_at', 'is_locked']
       read_only_fields = ['id', 'user', 'challenge', 'created_at']

    def get_is_locked(self, obj):
        # Post-to-unlock, per day (api/views/visibility.py). Locked unless it's
        # your own reel, a reel shared with the gym, or you've posted today.
        from api.views.visibility import reel_locked_for
        cache = self.context.setdefault('_posted_today', {})
        return reel_locked_for(self.context['request'].user, obj, cache)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        # A locked reel must not leak its content: the client only gets enough
        # to draw the "post to unlock" placeholder. Enforced here, not in the app.
        if data.get('is_locked'):
            for field in ('video', 'caption', 'detected_reps', 'claimed_reps'):
                data[field] = None
            data['rep_timestamps'] = []
        return data

    def create(self, validated_data):
        # Ensure 'challenge' is passed in context
        challenge = validated_data.pop('challenge', None)
        if not challenge:
            raise serializers.ValidationError("Challenge context is missing.")
        validated_data['challenge'] = challenge
        return super().create(validated_data)

    def validate_video(self, value):
        allowed = ('.mp4', '.mov', '.avi', '.mkv')
        if not value.name.lower().endswith(allowed):
            raise serializers.ValidationError(
                f'Unsupported video format. Allowed: {", ".join(allowed)}'
            )
        max_size = 500 * 1024 * 1024  # 500 MB
        if value.size > max_size:
            raise serializers.ValidationError('Video file too large. Maximum size is 500 MB.')
        return value


class RepLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = RepLog
        fields = ['id', 'challenge', 'reps_completed', 'logged_at', 'notes', 'created_at']
        read_only_fields = ['id', 'created_at']


class ChallengeInviteSerializer(serializers.ModelSerializer):
    sender = serializers.StringRelatedField(read_only=True)
    recipient = serializers.StringRelatedField(read_only=True)
    challenge_title = serializers.CharField(source='challenge.title', read_only=True)
    challenge_type = serializers.CharField(source='challenge.challenge_type', read_only=True)

    class Meta:
        model = ChallengeInvite
        fields = ['id', 'sender', 'recipient', 'challenge', 'challenge_title',
                  'challenge_type', 'status', 'created_at']
        read_only_fields = ['id', 'sender', 'recipient', 'challenge_title',
                            'challenge_type', 'created_at']


class AccomplishmentSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)
    challenge = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Accomplishment
        fields = ['id', 'user', 'challenge', 'description', 'created_at']
        read_only_fields = ['id', 'user', 'challenge', 'created_at']
