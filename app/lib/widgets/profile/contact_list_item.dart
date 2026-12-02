import 'package:flutter/material.dart';

class ContactListItem extends StatelessWidget {
  final String name;

  const ContactListItem({super.key, required this.name});

  @override
  Widget build(BuildContext context) {
    return ListTile(
      leading: CircleAvatar(
        backgroundImage:
            AssetImage('assets/avatars/$name.jpg'), // Replace with actual path
      ),
      title: Text(name),
      trailing: TextButton(
        onPressed: () {
          // TODO: Implement share functionality
        },
        child: const Text('Share', style: TextStyle(color: Colors.blue)),
      ),
    );
  }
}
