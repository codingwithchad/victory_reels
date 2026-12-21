import 'package:flutter/material.dart';
import 'package:victoryreelsapp/widgets/onboarding/onboard_progress_bar.dart';

class GoalsScreen extends StatefulWidget {
  const GoalsScreen({super.key});

  @override
  _GoalsScreenState createState() => _GoalsScreenState();
}

class _GoalsScreenState extends State<GoalsScreen> {
  List<String> goals = [
    'Track physical activity',
    'Improve fitness levels',
    'Weight management',
    'Develop health habits',
    'Increase motivation and accountability',
    'Personalize workout routine',
  ];

  String? selectedGoal;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Victory Reels'),
        leading: IconButton(
          icon: const Icon(Icons.arrow_back),
          onPressed: () {
            Navigator.pop(context);
          },
        ),
      ),
      body: Padding(
        padding: const EdgeInsets.all(20.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            OnboardingProgressBar(currentStep: 5, totalSteps: 6),
            const Text(
              'What are your goals?',
              style: TextStyle(
                fontSize: 24,
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 10),
            Text(
              'Tell us your goals to help us tailor the app to your needs.',
              style: TextStyle(
                fontSize: 16,
                color: Colors.grey[600],
              ),
            ),
            const SizedBox(height: 20),
            Expanded(
              child: ListView.builder(
                itemCount: goals.length,
                itemBuilder: (context, index) {
                  return GestureDetector(
                    onTap: () {
                      setState(() {
                        selectedGoal = goals[index];
                      });
                    },
                    child: Card(
                      elevation: 2,
                      color: selectedGoal == goals[index]
                          ? Colors.blue.shade50
                          : Colors.white,
                      child: ListTile(
                        leading: Icon(
                          Icons.check_circle,
                          color: selectedGoal == goals[index]
                              ? Colors.blue
                              : Colors.grey,
                        ),
                        title: Text(goals[index]),
                      ),
                    ),
                  );
                },
              ),
            ),
            const SizedBox(height: 20),
            ElevatedButton(
              onPressed: () {
                // Optionally log or store the selected goal here.
                // Invite-friends step skipped — the gym is the social
                // boundary; members join via gym invite code instead.
                Navigator.pushNamed(
                    context, '/push_notification_permission_screen');
              },
              style: ElevatedButton.styleFrom(
                minimumSize: const Size(double.infinity, 50),
              ),
              child: const Text('Next'),
            ),
          ],
        ),
      ),
    );
  }
}
