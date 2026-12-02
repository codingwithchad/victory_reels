from django.db.models import Q
from api.models.friendship import Friendship

def get_friends(user):
    friendships = Friendship.objects.filter(Q(user1=user) | Q(user2=user))
    return [f.user2 if f.user1 == user else f.user1 for f in friendships]
