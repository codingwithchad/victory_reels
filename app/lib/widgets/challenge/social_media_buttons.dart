import 'package:flutter/material.dart';

class SocialMediaButtons extends StatelessWidget {
  const SocialMediaButtons({super.key});

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceAround,
      children: [
        IconButton(
          icon: const Icon(Icons.camera, color: Colors.purple),
          onPressed: () {}, // Instagram placeholder
          tooltip: 'Instagram',
        ),
        IconButton(
          icon: const Icon(Icons.facebook, color: Colors.blue),
          onPressed: () {}, // Facebook placeholder
          tooltip: 'Facebook',
        ),
        IconButton(
          icon: const Icon(Icons.snapchat, color: Colors.yellow),
          onPressed: () {}, // Snapchat placeholder
          tooltip: 'Snapchat',
        ),
        IconButton(
          icon: const Icon(Icons.alternate_email, color: Colors.black),
          onPressed: () {}, // Twitter/X placeholder
          tooltip: 'Twitter/X',
        ),
      ],
    );
  }
}
