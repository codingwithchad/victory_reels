import 'package:flutter/material.dart';
import 'package:victoryreelsapp/widgets/onboarding/onboard_progress_bar.dart';

class UsernameScreen extends StatelessWidget {
  final TextEditingController usernameController = TextEditingController();

  UsernameScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Victory Reels'),
      ),
      body: Padding(
        padding: const EdgeInsets.all(20.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            OnboardingProgressBar(currentStep: 3, totalSteps: 6),
            const Text('Create your username',
                style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold)),
            const SizedBox(height: 10),
            const Text(
                'Your username is unique, you can always change it later.'),
            const SizedBox(height: 20),
            TextField(
              controller: usernameController,
              decoration: const InputDecoration(labelText: '@username'),
            ),
            const Spacer(),
            ElevatedButton(
              onPressed: () {
                Navigator.pushNamed(context, '/profile_picture_screen');
              },
              style: ElevatedButton.styleFrom(
                  minimumSize: const Size(double.infinity, 50)),
              child: const Text('Next'),
            ),
          ],
        ),
      ),
    );
  }
}
