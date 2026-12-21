import 'package:flutter/material.dart';
import 'dart:async';
import '../../routes.dart';
import '../../services/api_service.dart';

class SplashScreen extends StatefulWidget {
  const SplashScreen({super.key});

  @override
  _SplashScreenState createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen> {
  @override
  void initState() {
    super.initState();
    _openApp();
  }

  /// Straight into the app when someone is already signed in on this phone;
  /// otherwise the welcome and login screens.
  Future<void> _openApp() async {
    bool signedIn = false;
    try {
      // Show the splash for at least a second, however fast the check is.
      final results = await Future.wait([
        ApiService.hasSession(),
        Future.delayed(const Duration(seconds: 1)),
      ]);
      signedIn = results[0] as bool;
    } catch (_) {}
    if (!mounted) return;
    Navigator.pushReplacementNamed(
      context,
      signedIn ? AppRoutes.browseChallenges : AppRoutes.welcome,
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor:
          const Color(0xFF003366), // Match background color from the image
      body: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Image.asset(
              'assets/splashscreen.png',
              width: 200, // Adjust size if needed
            ),
            const SizedBox(height: 20),
            const Text(
              'Victory Reels',
              style: TextStyle(
                fontSize: 30,
                color: Colors.white,
                fontWeight: FontWeight.bold,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
