import 'package:flutter/material.dart';

class FaqItem extends StatelessWidget {
  final String question;

  const FaqItem({super.key, required this.question});

  @override
  Widget build(BuildContext context) {
    return ExpansionTile(
      title:
          Text(question, style: const TextStyle(fontWeight: FontWeight.bold)),
      children: const [
        Padding(
          padding: EdgeInsets.symmetric(horizontal: 15, vertical: 10),
          child: Text(
            'This is a placeholder answer. Please replace with the actual answer for this FAQ item.',
            style: TextStyle(color: Colors.grey),
          ),
        ),
      ],
    );
  }
}
