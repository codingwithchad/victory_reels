import 'package:flutter/material.dart';
import 'package:victoryreelsapp/widgets/onboarding/onboard_progress_bar.dart';

class BirthdayScreen extends StatelessWidget {
  final TextEditingController birthdayController = TextEditingController();

  BirthdayScreen({super.key});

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
            OnboardingProgressBar(currentStep: 2, totalSteps: 6),
            const Text('When is your birthday?',
                style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold)),
            const SizedBox(height: 10),
            const Text('You must be 18+ to use this app.'),
            const SizedBox(height: 20),
            TextField(
              controller: birthdayController,
              decoration: const InputDecoration(
                labelText: 'DD / MM / YY',
              ),
            ),
            const Spacer(),
            ElevatedButton(
              onPressed: () {
                Navigator.pushNamed(context, '/username_screen');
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
