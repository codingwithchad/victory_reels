import 'package:flutter/material.dart';
import 'package:victoryreelsapp/constants.dart'; // Ensure baseUrl is defined here
import 'package:flutter/services.dart';

class InviteLinkSection extends StatelessWidget {
  final String challengeId;

  const InviteLinkSection({super.key, required this.challengeId});

  @override
  Widget build(BuildContext context) {
    final String inviteLink = '$baseUrl/api/challenges/$challengeId/invite/';

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Challenge Link',
            style: TextStyle(fontWeight: FontWeight.bold)),
        const SizedBox(height: 10),
        TextField(
          readOnly: true,
          controller: TextEditingController(text: inviteLink),
          decoration: InputDecoration(
            filled: true,
            fillColor: Colors.grey[200],
            suffixIcon: IconButton(
              icon: const Icon(Icons.copy),
              onPressed: () {
                Clipboard.setData(ClipboardData(text: inviteLink)); // Fixed
              },
            ),
            border: OutlineInputBorder(
              borderRadius: BorderRadius.circular(8),
              borderSide: BorderSide.none,
            ),
          ),
        ),
      ],
    );
  }
}
