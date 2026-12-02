import 'package:flutter/material.dart';
import 'screens/gateway/splash_screen.dart';
import 'screens/gateway/welcome_screen.dart';
import 'screens/gateway/login_screen.dart';
import 'screens/onboarding/name_screen.dart';
import 'screens/onboarding/birthday_screen.dart';
import 'screens/onboarding/username_screen.dart';
import 'screens/onboarding/profile_picture_screen.dart';
import 'screens/onboarding/goals_screen.dart';
import 'screens/onboarding/invite_friends_screen.dart';
import 'screens/onboarding/push_notification_permission_screen.dart';
import 'screens/main_screen.dart';

class AppRoutes {
  static const String splash = '/splash_screen';
  static const String welcome = '/welcome_screen';
  static const String login = '/login_screen';
  static const String name = '/name_screen';
  static const String birthday = '/birthday_screen';
  static const String username = '/username_screen';
  static const String profilePicture = '/profile_picture_screen';
  static const String goals = '/goals_screen';
  static const String inviteFriends = '/invite_friends_screen';
  static const String pushNotification = '/push_notification_permission_screen';
  static const String browseChallenges = '/browse_challenges_screen';
  static const String victoryReelRecording = '/victory_reel_recording';
  static const String victoryReelTrim = '/victory_reel_trim';
  static const String leaderboard = '/leaderboard_screen';

  static Map<String, WidgetBuilder> routes = {
    splash: (context) => const SplashScreen(),
    welcome: (context) => const WelcomeScreen(),
    login: (context) => const LoginScreen(),
    name: (context) => NameScreen(),
    birthday: (context) => BirthdayScreen(),
    username: (context) => UsernameScreen(),
    profilePicture: (context) => const ProfilePictureScreen(),
    goals: (context) => const GoalsScreen(),
    inviteFriends: (context) => const InviteFriendsScreen(),
    pushNotification: (context) => const PushNotificationPermissionScreen(),
    browseChallenges: (context) => const MainScreen(initialIndex: 0),
  };
}
