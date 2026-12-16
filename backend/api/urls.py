from django.urls import path
from api.views import (
    InitializeSessionView, BasicDetailsView,
    UsernameView, ProfilePictureView, FinalizeRegistrationView,
    UserProfileDetailView, ChangePasswordView, UserStatisticsView
)
from rest_framework_simplejwt.views import TokenRefreshView
from api.views.challenge_views import (
    ChallengeDetailView,
    PublicChallengesView,
    UserChallengesView,
    FriendsChallengesView,
    ChallengeFeedView,
    AccomplishmentView,
    ChallengeLeaderboardView,
)
from api.views.auth_view import CustomTokenObtainPairView
from api.views.friend_request_views import (
    SendFriendRequestView,
    ManageFriendRequestView,
    FriendsListView,
    RemoveFriendView,
    SearchFriendsView,
)
from api.views.video_upload_views import VictoryReelUploadView, VideoStatusView
from api.views.demo_views import ChallengeDemoListView
from api.views.coach_views import (
    CoachMeView,
    CoachChallengeListCreateView,
    CoachChallengeDetailView,
    CoachDemoView,
    CoachReviewListView,
    CoachReviewReelView,
    GymStaffView,
    GymMemberRoleView,
)
from api.views.challenge_video_views import MyChallengeUploadsView, VictoryReelView
from api.views.friend_feed_views import FriendsChallengeFeedView, FriendsVictoryReelsView
from api.views.rep_log_views import LogRepsView, MyProgressView
from api.views.password_reset_views import ForgotPasswordView, ResetPasswordView
from api.views.notification_views import (
    RegisterDeviceView,
    NotificationListView,
    MarkNotificationReadView,
    MarkAllReadView,
)
from api.views.gym_views import (
    GymCreateView,
    JoinGymView,
    MyGymsView,
    GymVictoryReelsView,
    GymChallengesView,
    GymMembersView,
)
from api.views.challenge_invite_views import (
    JoinChallengeView,
    LeaveChallengeView,
    InviteToChallengeView,
    PendingInvitesView,
    RespondToInviteView,
)

urlpatterns = [
    path('token/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    path('auth/forgot-password/', ForgotPasswordView.as_view(), name='forgot-password'),
    path('auth/reset-password/', ResetPasswordView.as_view(), name='reset-password'),

    path('onboarding/initialize/', InitializeSessionView.as_view(), name='onboarding-initialize'),
    path('onboarding/details/<uuid:session_id>/', BasicDetailsView.as_view(), name='onboarding-details'),
    path('onboarding/username/<uuid:session_id>/', UsernameView.as_view(), name='onboarding-username'),
    path('onboarding/profile-picture/<uuid:session_id>/', ProfilePictureView.as_view(), name='onboarding-profile-picture'),
    path('onboarding/finalize/<uuid:session_id>/', FinalizeRegistrationView.as_view(), name='onboarding-finalize'),

    path('user/profile/', UserProfileDetailView.as_view(), name='user-profile'),
    path('user/change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('user/statistics/', UserStatisticsView.as_view(), name='user-statistics'),

    path('challenges/<uuid:pk>/', ChallengeDetailView.as_view(), name='challenge-detail'),
    path('challenges/public/', PublicChallengesView.as_view(), name='public-challenges'),
    path('challenges/my/', UserChallengesView.as_view(), name='user-challenges'),
    path('challenges/friends/', FriendsChallengesView.as_view(), name='friends-challenges'),

    path('challenges/<uuid:challenge_id>/log-reps/', LogRepsView.as_view(), name='challenge-log-reps'),
    path('challenges/<uuid:challenge_id>/my-progress/', MyProgressView.as_view(), name='challenge-my-progress'),
    path('challenges/<uuid:challenge_id>/feed/', ChallengeFeedView.as_view(), name='challenge-feed'),
    path('challenges/<uuid:challenge_id>/upload/', VictoryReelUploadView.as_view(), name='challenge-video-upload'),
    path('challenges/videos/<uuid:video_id>/status/', VideoStatusView.as_view(), name='video-status'),
    path('challenges/<uuid:challenge_id>/videos/', MyChallengeUploadsView.as_view(), name='challenge-video-list'),
    path('challenges/<uuid:challenge_id>/victory-reels/', VictoryReelView.as_view(), name='victory-reels'),
    path('challenges/<uuid:challenge_id>/demos/', ChallengeDemoListView.as_view(), name='challenge-demos'),

    path('friends/request/', SendFriendRequestView.as_view(), name='send_friend_request'),
    path('friends/manage/<int:pk>/', ManageFriendRequestView.as_view(), name='manage_friend_request'),
    path('friends/list/', FriendsListView.as_view(), name='friends_list'),
    path('friends/<int:friend_id>/remove/', RemoveFriendView.as_view(), name='remove_friend'),
    path('friends/search/', SearchFriendsView.as_view(), name='search_friends'),

    path('challenges/invites/', PendingInvitesView.as_view(), name='challenge-invites'),
    path('challenges/invites/<int:pk>/respond/', RespondToInviteView.as_view(), name='challenge-invite-respond'),
    path('challenges/<uuid:pk>/join/', JoinChallengeView.as_view(), name='challenge-join'),
    path('challenges/<uuid:pk>/leave/', LeaveChallengeView.as_view(), name='challenge-leave'),
    path('challenges/<uuid:pk>/invite/', InviteToChallengeView.as_view(), name='challenge-invite'),

    path('challenges/friends/feed/', FriendsChallengeFeedView.as_view(), name='friends-challenge-feed'),
    path('challenges/friends/victory-reels/', FriendsVictoryReelsView.as_view(), name='friends-victory-reels'),

    path('challenges/<uuid:challenge_id>/accomplishments/', AccomplishmentView.as_view(), name='challenge-accomplishments'),
    path('challenges/<uuid:challenge_id>/leaderboard/', ChallengeLeaderboardView.as_view(), name='challenge-leaderboard'),

    path('gyms/create/', GymCreateView.as_view(), name='gym-create'),
    path('gyms/join/', JoinGymView.as_view(), name='gym-join'),
    path('gyms/my/', MyGymsView.as_view(), name='my-gyms'),
    path('gyms/<uuid:gym_id>/victory-reels/', GymVictoryReelsView.as_view(), name='gym-victory-reels'),
    path('gyms/<uuid:gym_id>/challenges/', GymChallengesView.as_view(), name='gym-challenges'),
    path('gyms/<uuid:gym_id>/members/', GymMembersView.as_view(), name='gym-members'),

    # The coach section (gym coaches and admins only; see api/coaching.py).
    path('coach/me/', CoachMeView.as_view(), name='coach-me'),
    path('coach/challenges/', CoachChallengeListCreateView.as_view(), name='coach-challenges'),
    path('coach/challenges/<uuid:pk>/', CoachChallengeDetailView.as_view(), name='coach-challenge'),
    path('coach/challenges/<uuid:challenge_id>/demos/<str:movement>/', CoachDemoView.as_view(), name='coach-demo'),
    path('coach/reviews/', CoachReviewListView.as_view(), name='coach-reviews'),
    path('coach/reviews/<uuid:reel_id>/', CoachReviewReelView.as_view(), name='coach-review'),
    path('coach/gyms/<uuid:gym_id>/staff/', GymStaffView.as_view(), name='coach-gym-staff'),
    path('coach/gyms/<uuid:gym_id>/staff/<int:user_id>/', GymMemberRoleView.as_view(), name='coach-gym-member-role'),

    path('notifications/', NotificationListView.as_view(), name='notification-list'),
    path('notifications/register-device/', RegisterDeviceView.as_view(), name='register-device'),
    path('notifications/read-all/', MarkAllReadView.as_view(), name='notifications-read-all'),
    path('notifications/<int:pk>/read/', MarkNotificationReadView.as_view(), name='notification-read'),
]
