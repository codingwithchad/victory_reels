import 'package:flutter/material.dart';

class SocialShareButtons extends StatelessWidget {
  const SocialShareButtons({super.key});

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceAround,
      children: [
        IconButton(
            icon: Icon(Icons.camera_alt, color: Colors.purple),
            onPressed: () {}),
        IconButton(
            icon: Icon(Icons.facebook, color: Colors.blue), onPressed: () {}),
        IconButton(
            icon: Icon(Icons.snapchat, color: Colors.yellow), onPressed: () {}),
        IconButton(
            icon: Icon(Icons.alternate_email, color: Colors.black),
            onPressed: () {}),
      ],
    );
  }
}
