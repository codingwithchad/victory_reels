from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt import serializers
from api.throttles import AuthRateThrottle

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)

        # Add custom claims here if needed
        token['username'] = user.username
        return token

    def validate(self, attrs):
        data = super().validate(attrs)

        # Ensure the user is active
        if not self.user.is_active:
            raise serializers.ValidationError('This account is inactive.')

        return data

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer
    throttle_classes = [AuthRateThrottle]
