import 'package:flutter/material.dart';
import 'package:permission_handler/permission_handler.dart';

class InviteFriendsScreen extends StatefulWidget {
  const InviteFriendsScreen({super.key});

  @override
  _InviteFriendsScreenState createState() => _InviteFriendsScreenState();
}

class _InviteFriendsScreenState extends State<InviteFriendsScreen> {
  bool permissionGranted = false;
  final Map<int, bool> _selectedContacts = {};

  @override
  void initState() {
    super.initState();
    _requestPermission(); // Request permission on load
  }

  Future<void> _requestPermission() async {
    PermissionStatus status = await Permission.contacts.request();
    setState(() {
      permissionGranted = status.isGranted;
    });
  }

  void _onInviteComplete() {
    // Navigate to the next step in onboarding (push notifications)
    Navigator.pushReplacementNamed(
        context, '/push_notification_permission_screen');
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Invite your friends',
            style: TextStyle(color: Colors.black)),
        backgroundColor: Colors.transparent,
        elevation: 0,
        iconTheme: const IconThemeData(color: Colors.black),
      ),
      body: Padding(
        padding: const EdgeInsets.all(20.0),
        child: Column(
          children: [
            permissionGranted
                ? _buildContactsList() // Show contacts if permission is granted
                : _buildPermissionRequest(), // Show permission prompt if not granted
          ],
        ),
      ),
    );
  }

  Widget _buildPermissionRequest() {
    return Column(
      children: [
        Text(
          'Grant Access to Contacts',
          style: TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 10),
        const Text(
          'To invite friends, please allow access to your contacts.',
          textAlign: TextAlign.center,
          style: TextStyle(color: Colors.grey, fontSize: 16),
        ),
        const SizedBox(height: 20),
        ElevatedButton(
          onPressed: _requestPermission,
          style: ElevatedButton.styleFrom(
            backgroundColor: Colors.blue.shade800,
            minimumSize: const Size(double.infinity, 50),
          ),
          child: const Text('Grant Access',
              style: TextStyle(fontSize: 18, color: Colors.white)),
        ),
      ],
    );
  }

  Widget _buildContactsList() {
    return Expanded(
      child: Column(
        children: [
          TextField(
            decoration: InputDecoration(
              hintText: 'Search contacts',
              prefixIcon: Icon(Icons.search, color: Colors.grey[700]),
              filled: true,
              fillColor: Colors.grey[200],
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(8),
                borderSide: BorderSide.none,
              ),
            ),
          ),
          const SizedBox(height: 20),
          Expanded(
            child: ListView.builder(
              itemCount: 8,
              itemBuilder: (context, index) {
                return ListTile(
                  leading: CircleAvatar(
                    backgroundImage:
                        AssetImage('assets/avatars/friend${index + 1}.jpg'),
                  ),
                  title:
                      const Text('Alisa Jane', style: TextStyle(fontSize: 16)),
                  subtitle: const Text('+123 456 789'),
                  trailing: Checkbox(
                    value: _selectedContacts[index] ?? false,
                    onChanged: (bool? value) {
                      setState(() {
                        _selectedContacts[index] = value ?? false;
                      });
                    },
                  ),
                );
              },
            ),
          ),
          ElevatedButton(
            onPressed: _onInviteComplete, // Navigate to next step
            style: ElevatedButton.styleFrom(
              backgroundColor: Colors.blue.shade800,
              minimumSize: const Size(double.infinity, 50),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(8),
              ),
            ),
            child: const Text('Invite Friends',
                style: TextStyle(fontSize: 18, color: Colors.white)),
          ),
          const SizedBox(height: 10),
          TextButton(
            onPressed: _onInviteComplete, // Skip inviting and continue
            child: const Text('Skip',
                style: TextStyle(fontSize: 16, color: Colors.grey)),
          ),
        ],
      ),
    );
  }
}
