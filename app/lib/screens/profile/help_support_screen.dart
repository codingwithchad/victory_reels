import 'package:flutter/material.dart';
import 'package:victoryreelsapp/widgets/profile/faq_item.dart';

class HelpSupportScreen extends StatelessWidget {
  const HelpSupportScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Get Help'),
        centerTitle: true,
        backgroundColor: Colors.white,
        titleTextStyle: const TextStyle(
          color: Colors.black,
          fontSize: 24,
          fontWeight: FontWeight.bold,
        ),
        iconTheme: const IconThemeData(color: Colors.black),
      ),
      body: Padding(
        padding: const EdgeInsets.all(20.0),
        child: Column(
          children: [
            ElevatedButton.icon(
              onPressed: () {
                // TODO: Implement email support functionality
              },
              icon: const Icon(Icons.email_outlined),
              label: const Text('Email us'),
              style: ElevatedButton.styleFrom(
                backgroundColor: Colors
                    .blue.shade800, // Use backgroundColor instead of primary
                minimumSize: const Size(double.infinity, 50),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(8),
                ),
              ),
            ),
            const SizedBox(height: 20),
            const FaqItem(question: 'How do I join a challenge?'),
            const FaqItem(question: 'How can I create a new challenge?'),
            const FaqItem(
                question: 'What happens if I miss a day in a challenge?'),
            const FaqItem(question: 'How do I record my challenge attempts?'),
            const FaqItem(
                question: 'How do I view my past challenge performances?'),
            const FaqItem(
                question: 'Can I participate in multiple challenges at once?'),
            const FaqItem(question: 'How can I change my email address?'),
          ],
        ),
      ),
    );
  }
}
