from rest_framework.views import APIView
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from api.models.friendrequest import FriendRequest
from api.models.friendship import Friendship
from api.serializers.friend_request_serializer import FriendRequestSerializer
from api.serializers.friendship_serializer import FriendshipSerializer
from api.models.user.user import UserProfile
from api.serializers.user_serializer import UserProfileSerializer

class SendFriendRequestView(generics.CreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = FriendRequestSerializer

    def post(self, request, *args, **kwargs):
        sender = request.user
        receiver_id = request.data.get('receiver')
        if not receiver_id:
            return Response({"error": "receiver is required."}, status=status.HTTP_400_BAD_REQUEST)

        receiver = get_object_or_404(UserProfile, pk=receiver_id)
        if receiver == sender:
            return Response({"error": "Cannot send a friend request to yourself."}, status=status.HTTP_400_BAD_REQUEST)

        friend_request, created = FriendRequest.objects.get_or_create(
            sender=sender,
            receiver=receiver,
            defaults={"status": "pending"}
        )
        if not created:
            return Response({"error": "Friend request already sent or pending."}, status=status.HTTP_400_BAD_REQUEST)

        return Response(FriendRequestSerializer(friend_request).data, status=status.HTTP_201_CREATED)


class ManageFriendRequestView(generics.UpdateAPIView):
    permission_classes = [IsAuthenticated]
    queryset = FriendRequest.objects.filter(status='pending')
    serializer_class = FriendRequestSerializer

    def patch(self, request, *args, **kwargs):
        friend_request = self.get_object()
        action = request.data.get('action')

        if action not in ['accept', 'decline']:
            return Response({"error": "Invalid action."}, status=status.HTTP_400_BAD_REQUEST)

        if friend_request.receiver != request.user:
            return Response({"error": "Permission denied."}, status=status.HTTP_403_FORBIDDEN)

        if action == 'accept':
            friend_request.status = 'accepted'
            Friendship.objects.create(user1=friend_request.sender, user2=friend_request.receiver)
        elif action == 'decline':
            friend_request.status = 'rejected'

        friend_request.save()
        return Response(FriendRequestSerializer(friend_request).data, status=status.HTTP_200_OK)


class FriendsListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = FriendshipSerializer

    def get_queryset(self):
        user = self.request.user
        return Friendship.objects.filter(Q(user1=user) | Q(user2=user))


class RemoveFriendView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, *args, **kwargs):
        friend_id = kwargs["friend_id"]
        user = request.user

        friendship = Friendship.objects.filter(
            Q(user1=user, user2_id=friend_id) | Q(user2=user, user1_id=friend_id)
        ).first()

        if not friendship:
            return Response({"error": "Friendship does not exist."}, status=status.HTTP_404_NOT_FOUND)

        # Hard delete: when someone unfriends, the relationship is gone (every
        # query treats any Friendship row as active, so a soft delete would
        # silently keep them friends).
        friendship.delete()
        FriendRequest.objects.filter(
            Q(sender=user, receiver_id=friend_id) | Q(sender_id=friend_id, receiver=user)
        ).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
    
class SearchFriendsView(generics.ListAPIView):
    """
    Search for users by username (partial) or email (exact match only).

    Email is deliberately NOT substring-searchable: "q=@gmail.com" would
    otherwise enumerate every user at a domain. You can only find someone by
    email if you already know their full address.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = UserProfileSerializer

    def get_queryset(self):
        query = self.request.query_params.get("q", "").strip()
        if not query:
            return UserProfile.objects.none()  # Return an empty queryset if no query provided

        if len(query) < 2:
            return UserProfile.objects.none()

        return (
            UserProfile.objects.filter(
                Q(username__icontains=query) | Q(email__iexact=query),
                is_active=True,
            )
            .exclude(id=self.request.user.id)
            .order_by('username')
        )
