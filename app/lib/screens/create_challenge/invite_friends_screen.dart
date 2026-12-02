import 'package:flutter/material.dart';
import 'package:victoryreelsapp/widgets/challenge/invite_link_section.dart';
import 'package:victoryreelsapp/widgets/challenge/friend_grid.dart';
import 'package:victoryreelsapp/screens/create_challenge/challenge_overview_screen.dart';

class InviteFriendsScreen extends StatelessWidget {
  final String challengeId;

  const InviteFriendsScreen({super.key, required this.challengeId});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Invite Friends'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            InviteLinkSection(challengeId: challengeId),
            const SizedBox(height: 20),
            const FriendGrid(),
            const SizedBox(height: 30),
            Row(
              children: [
                Expanded(
                  child: ElevatedButton(
                    onPressed: () {
                      Navigator.pushReplacement(
                        context,
                        MaterialPageRoute(
                          builder: (context) =>
                              ChallengeOverviewScreen(challengeId: challengeId),
                        ),
                      );
                    },
                    child: const Text('Share Challenge'),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: OutlinedButton(
                    onPressed: () => Navigator.pop(context),
                    child: const Text('Edit Challenge'),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
