from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from api.models.notification import DeviceToken, Notification

PAGE_SIZE = 20


class RegisterDeviceView(APIView):
    """POST /api/notifications/register-device/ — upsert an FCM token."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        token = request.data.get('token', '').strip()
        platform = request.data.get('platform', DeviceToken.PLATFORM_ANDROID)

        if not token:
            return Response({'error': 'token is required.'}, status=status.HTTP_400_BAD_REQUEST)

        if platform not in (DeviceToken.PLATFORM_ANDROID, DeviceToken.PLATFORM_IOS):
            return Response(
                {'error': f'platform must be "{DeviceToken.PLATFORM_ANDROID}" or "{DeviceToken.PLATFORM_IOS}".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        obj, created = DeviceToken.objects.update_or_create(
            token=token,
            defaults={'user': request.user, 'platform': platform},
        )
        return Response(
            {'registered': True, 'created': created},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class NotificationListView(APIView):
    """GET /api/notifications/?page=N — paginated list with unread count."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Notification.objects.filter(user=request.user).order_by('-created_at')
        unread_count = qs.filter(read=False).count()
        total = qs.count()

        try:
            page = max(1, int(request.query_params.get('page', 1)))
        except (ValueError, TypeError):
            page = 1

        offset = (page - 1) * PAGE_SIZE
        notifications = list(qs.values(
            'id', 'notification_type', 'title', 'body', 'data', 'read', 'created_at'
        )[offset:offset + PAGE_SIZE])

        return Response({
            'unread_count': unread_count,
            'count': total,
            'next': page * PAGE_SIZE < total,
            'notifications': notifications,
        })


class MarkNotificationReadView(APIView):
    """POST /api/notifications/<id>/read/ — mark a single notification as read."""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        updated = Notification.objects.filter(pk=pk, user=request.user).update(read=True)
        if not updated:
            return Response({'error': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response({'read': True})


class MarkAllReadView(APIView):
    """POST /api/notifications/read-all/ — mark every notification as read."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        count = Notification.objects.filter(user=request.user, read=False).update(read=True)
        return Response({'marked_read': count})
