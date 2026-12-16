import 'package:flutter/material.dart';
// Import the navigation

class GetHelpScreen extends StatelessWidget {
  const GetHelpScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Get Help"),
        backgroundColor: Colors.blue.shade800,
      ),
      body: ListView(
        padding: const EdgeInsets.all(16.0),
        children: [
          ListTile(
            leading: const Icon(Icons.email),
            title: const Text("Email us"),
            onTap: () {
              // Logic to send email
            },
          ),
          const Divider(),
          ExpansionTile(
            title: const Text("How do I join a challenge?"),
            children: [
              Padding(
                padding: const EdgeInsets.all(8.0),
                child: const Text(
                    "To join a challenge, simply browse the available challenges and click on 'Join'."),
              )
            ],
          ),
          ExpansionTile(
            title: const Text("How can I create a new challenge?"),
            children: [
              Padding(
                padding: const EdgeInsets.all(8.0),
                child: const Text(
                    "Challenges are created by your gym's coaches. If you coach, open Profile, then Coach section. To start your own group, start a gym from My Gym: you become its admin and can create challenges."),
              )
            ],
          ),
          ExpansionTile(
            title: const Text("How do I view my past challenge performances?"),
            children: [
              Padding(
                padding: const EdgeInsets.all(8.0),
                child: const Text(
                    "You can view your past performances under 'My Challenges' in the app."),
              )
            ],
          ),
          ExpansionTile(
            title:
                const Text("Can I participate in multiple challenges at once?"),
            children: [
              Padding(
                padding: const EdgeInsets.all(8.0),
                child: const Text(
                    "Yes, you can join multiple challenges and track your progress."),
              )
            ],
          ),
        ],
      ),
    );
  }
}
