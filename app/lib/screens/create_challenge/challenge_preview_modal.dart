import 'package:flutter/material.dart';
import 'package:victoryreelsapp/services/api_service.dart';
import 'package:victoryreelsapp/screens/challenges/challenge_details_screen.dart';

class ChallengePreviewModal extends StatelessWidget {
  final Map<String, dynamic> challengeData;

  const ChallengePreviewModal({super.key, required this.challengeData});

  void _createChallenge(BuildContext context) async {
    try {
      final response = await ApiService.createChallenge(challengeData);
      Navigator.pushReplacement(
        context,
        MaterialPageRoute(
          builder: (context) => ChallengeDetailsScreen(
            challengeId: response['id'],
            challengeTitle: response['title'],
          ),
        ),
      );
    } catch (e) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Failed to create challenge: $e')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Preview Challenge'),
        backgroundColor: Colors.blue.shade800,
      ),
      body: Padding(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              challengeData['title'] ?? 'No Title',
              style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 10),
            Text(
              challengeData['description'] ?? 'No Description',
              style: const TextStyle(fontSize: 16),
            ),
            const SizedBox(height: 20),
            ElevatedButton(
              onPressed: () => _createChallenge(context),
              child: const Text('Confirm and Create'),
            ),
          ],
        ),
      ),
    );
  }
}
