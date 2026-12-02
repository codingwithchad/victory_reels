import 'package:flutter/material.dart';
import 'package:victoryreelsapp/widgets/profile/social_share_buttons.dart';
import 'package:victoryreelsapp/widgets/profile/contact_list_item.dart';

class ShareProfileScreen extends StatelessWidget {
  const ShareProfileScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Share Profile'),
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
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Profile Public Link',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 10),
            TextField(
              readOnly: true,
              decoration: InputDecoration(
                hintText: 'https://Repbattle/username',
                filled: true,
                fillColor: Colors.grey[200],
                suffixIcon: IconButton(
                  icon: const Icon(Icons.copy),
                  onPressed: () {
                    // TODO: Implement copy link functionality
                  },
                ),
                border: OutlineInputBorder(
                  borderRadius: BorderRadius.circular(8),
                  borderSide: BorderSide.none,
                ),
              ),
            ),
            const SizedBox(height: 20),
            const SocialShareButtons(),
            const SizedBox(height: 20),
            const Text('Contacts',
                style: TextStyle(fontWeight: FontWeight.bold)),
            const SizedBox(height: 10),
            const ContactListItem(name: 'Maria'),
            const ContactListItem(name: 'James'),
            const ContactListItem(name: 'Nick'),
            const ContactListItem(name: 'Sheldon'),
            const ContactListItem(name: 'Ankit'),
            const ContactListItem(name: 'Naila'),
          ],
        ),
      ),
    );
  }
}
