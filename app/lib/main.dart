import 'package:flutter/material.dart';
import 'package:firebase_core/firebase_core.dart';
import 'firebase_options.dart';
import 'routes.dart';
import 'services/api_service.dart';
import 'screens/challenges/victory_reel_recording_screen.dart';
import 'screens/challenges/victory_reel_trim_screen.dart';
import 'screens/challenges/leaderboard_screen.dart';
import 'dart:io' show Platform;

/// Global navigator key — lets ApiService redirect to login on 401
/// without needing a BuildContext.
final GlobalKey<NavigatorState> navigatorKey = GlobalKey<NavigatorState>();

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await Firebase.initializeApp(
    options: Platform.isAndroid
        ? DefaultFirebaseOptions.android
        : DefaultFirebaseOptions.ios,
  );
  ApiService.navigatorKey = navigatorKey;
  runApp(const VictoryReelsApp());
}

class VictoryReelsApp extends StatelessWidget {
  const VictoryReelsApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Victory Reels',
      navigatorKey: navigatorKey,
      theme: ThemeData(
        primarySwatch: Colors.blue,
      ),
      initialRoute: AppRoutes.splash,
      routes: AppRoutes.routes,
      onGenerateRoute: (settings) {
        switch (settings.name) {
          case AppRoutes.victoryReelRecording:
            final args = settings.arguments as Map<String, dynamic>;
            return MaterialPageRoute(
              builder: (context) => VictoryReelRecordingScreen(
                challengeId: args['challengeId'],
                challengeTitle: args['challengeTitle'],
                exerciseType: args['exerciseType'],
                recordingSeconds: args['recordingSeconds'] ?? 20,
              ),
            );
          case AppRoutes.victoryReelTrim:
            final args = settings.arguments as Map<String, dynamic>;
            return MaterialPageRoute(
              builder: (context) => VictoryReelTrimScreen(
                videoPath: args['videoPath'],
                challengeId: args['challengeId'],
                challengeTitle: args['challengeTitle'],
                exerciseType: args['exerciseType'],
                detectedCount: args['detectedCount'],
              ),
            );
          case AppRoutes.leaderboard:
            final args = settings.arguments as Map<String, dynamic>;
            return MaterialPageRoute(
              builder: (context) => LeaderboardScreen(
                challengeId: args['challengeId'],
              ),
            );
          default:
            return null;
        }
      },
    );
  }
}
