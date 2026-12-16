from rest_framework import serializers
from api.models.challenge import (
    Challenge,
    ChallengeDemo,
    ChallengeParticipant,
    ChallengeInvite,
    RepLog,
    ChallengeFeed,
    VictoryReel,
    Accomplishment
)


def _is_coach(serializer, obj):
    request = serializer.context.get('request')
    return bool(request and request.user.is_authenticated
                and obj.created_by_id == request.user.id)


class ChallengeSerializer(serializers.ModelSerializer):
    created_by = serializers.StringRelatedField(read_only=True)
    # The creator coaches the challenge; taking part is their choice.
    join_as_participant = serializers.BooleanField(write_only=True, default=True)
    is_coach = serializers.SerializerMethodField()
    effective_depth_angle = serializers.IntegerField(read_only=True)

    class Meta:
        model = Challenge
        fields = '__all__'

    def get_is_coach(self, obj):
        return _is_coach(self, obj)

    def create(self, validated_data):
        validated_data.pop('join_as_participant', None)
        return super().create(validated_data)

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

        depth = data.get('depth_angle')
        if depth is not None:
            movement = data.get('challenge_type')
            limits = Challenge.DEPTH_ANGLE_RANGES.get(movement)
            if limits is None:
                raise serializers.ValidationError(
                    {'depth_angle': f'{movement} has no depth standard.'}
                )
            low, high = limits
            if not low <= depth <= high:
                raise serializers.ValidationError(
                    {'depth_angle': f'For {movement} the depth angle must be '
                                    f'between {low} and {high} degrees.'}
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


class ChallengeDemoSerializer(serializers.ModelSerializer):
    """A coach's demo of one movement: a video file or a link."""
    video = serializers.FileField(source='video_file', read_only=True)

    class Meta:
        model = ChallengeDemo
        fields = ['id', 'challenge', 'movement', 'video', 'video_url', 'updated_at']
        read_only_fields = fields


class ChallengeDetailSerializer(serializers.ModelSerializer):
    participants_count = serializers.IntegerField(source='challengeparticipant_set.count', read_only=True)
    is_active = serializers.SerializerMethodField()
    is_participant = serializers.SerializerMethodField()
    is_coach = serializers.SerializerMethodField()
    effective_depth_angle = serializers.IntegerField(read_only=True)
    demos = ChallengeDemoSerializer(many=True, read_only=True)
    victory_reels = serializers.SerializerMethodField()

    class Meta:
        model = Challenge
        fields = [
            'id', 'title', 'description', 'challenge_type', 'reps_required',
            'daily_reps_required', 'scoring_type', 'start_date', 'end_date',
            'start_time', 'end_time', 'duration', 'attempt_seconds', 'difficulty', 'image',
            'max_participants', 'gym', 'open_to_gym', 'depth_angle', 'effective_depth_angle',
            'created_by', 'created_at', 'is_active', 'participants_count', 'is_participant',
            'is_coach', 'demos', 'victory_reels'
        ]

    def get_is_coach(self, obj):
        return _is_coach(self, obj)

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
    """A posted reel as the feeds show it (read-only; reels are created by
    uploading an attempt). `video` is the transcoded file the feed plays."""
    user = serializers.StringRelatedField(read_only=True)
    video = serializers.FileField(source='processed_file', read_only=True)
    is_locked = serializers.SerializerMethodField()

    class Meta:
       model = VictoryReel
       fields = ['id', 'challenge', 'user', 'video', 'caption', 'detected_reps', 'claimed_reps',
                 'rep_timestamps', 'share_with_gym', 'verified_reps', 'review_note',
                 'reviewed_at', 'created_at', 'is_locked']
       read_only_fields = fields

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
            for field in ('video', 'caption', 'detected_reps', 'claimed_reps',
                          'verified_reps', 'review_note', 'reviewed_at'):
                data[field] = None
            data['rep_timestamps'] = []
        return data


class ReelReviewSerializer(serializers.Serializer):
    """The coach's ruling on one attempt."""
    verified_reps = serializers.IntegerField(min_value=0, max_value=10000)
    review_note = serializers.CharField(max_length=255, required=False, allow_blank=True, default='')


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
