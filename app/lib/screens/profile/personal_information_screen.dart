import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:victoryreelsapp/services/api_service.dart';
import 'package:victoryreelsapp/constants.dart';
import 'dart:io';

class PersonalInformationScreen extends StatefulWidget {
  const PersonalInformationScreen({super.key});

  @override
  _PersonalInformationScreenState createState() =>
      _PersonalInformationScreenState();
}

class _PersonalInformationScreenState extends State<PersonalInformationScreen> {
  final TextEditingController _nameController = TextEditingController();
  final TextEditingController _usernameController = TextEditingController();
  final TextEditingController _dobController = TextEditingController();
  final TextEditingController _bioController = TextEditingController();

  String? _profilePicture = defaultAvatarPath;

  bool _hasUnsavedChanges = false;

  @override
  void initState() {
    super.initState();
    _loadUserProfile();
  }

  void _loadUserProfile() async {
    try {
      final userProfile = await ApiService.fetchUserProfile();
      setState(() {
        _nameController.text = userProfile['first_name'] ?? '';
        _usernameController.text = userProfile['username'] ?? '';
        _dobController.text = userProfile['date_of_birth'] ?? '';
        _bioController.text = userProfile['bio'] ?? '';
        _profilePicture = userProfile['profile_picture'] ?? defaultAvatarPath;
      });
    } catch (e) {
      print('Error fetching profile: $e');
    }
  }

  Future<void> _selectProfilePicture() async {
    final ImagePicker picker = ImagePicker();
    final XFile? pickedFile =
        await picker.pickImage(source: ImageSource.gallery);

    if (pickedFile != null) {
      setState(() {
        _profilePicture = pickedFile.path;
        _hasUnsavedChanges = true;
      });
    }
  }

  void _saveUserProfile() async {
    try {
      await ApiService.updateUserProfile(
        firstName: _nameController.text,
        lastName: _usernameController.text,
        bio: _bioController.text,
        profilePicturePath:
            _profilePicture != defaultAvatarPath ? _profilePicture : null,
      );
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Profile updated successfully')),
      );
      _hasUnsavedChanges = false;
      Navigator.pop(context); // Return to ProfileScreen
    } catch (e) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Failed to update profile: $e')),
      );
    }
  }

  Future<bool> _onWillPop() async {
    if (_hasUnsavedChanges) {
      final shouldDiscard = await showDialog<bool>(
        context: context,
        builder: (BuildContext context) {
          return AlertDialog(
            title: const Text('Unsaved Changes'),
            content: const Text(
                'You have unsaved changes. Are you sure you want to discard them?'),
            actions: [
              TextButton(
                onPressed: () => Navigator.of(context).pop(false),
                child: const Text('Cancel'),
              ),
              TextButton(
                onPressed: () => Navigator.of(context).pop(true),
                child: const Text('Discard'),
              ),
            ],
          );
        },
      );
      return shouldDiscard ?? false;
    }
    return true;
  }

  @override
  Widget build(BuildContext context) {
    return WillPopScope(
      onWillPop: _onWillPop,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Edit Personal Information'),
          backgroundColor: Colors.blue.shade800,
          leading: IconButton(
            icon: const Icon(Icons.arrow_back),
            onPressed: () async {
              if (await _onWillPop()) {
                Navigator.pop(context); // Return to ProfileScreen
              }
            },
          ),
        ),
        body: Padding(
          padding: const EdgeInsets.all(16.0),
          child: ListView(
            children: [
              CircleAvatar(
                radius: 50,
                backgroundImage: _profilePicture != null &&
                        _profilePicture!.isNotEmpty
                    ? (_profilePicture!
                            .startsWith('http') // Check if it's a URL
                        ? NetworkImage(_profilePicture!)
                        : FileImage(File(_profilePicture!))) as ImageProvider
                    : const AssetImage(defaultAvatarPath),
                onBackgroundImageError: (_, __) => setState(() {
                  _profilePicture =
                      defaultAvatarPath; // Fallback to default avatar
                }),
              ),
              TextButton(
                onPressed: _selectProfilePicture,
                child: const Text('Change Picture',
                    style: TextStyle(color: Colors.blue)),
              ),
              _buildTextField('Name', _nameController),
              _buildTextField('Username', _usernameController),
              _buildTextField('Date of Birth', _dobController),
              _buildTextField('Bio', _bioController, maxLines: 3),
              const SizedBox(height: 20),
              ElevatedButton(
                onPressed: _saveUserProfile,
                child: const Text('Save Changes'),
              ),
              TextButton(
                onPressed: () async {
                  if (await _onWillPop()) {
                    Navigator.pop(
                        context); // Cancel and return to ProfileScreen
                  }
                },
                child: const Text(
                  'Cancel',
                  style: TextStyle(color: Colors.blue),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildTextField(String label, TextEditingController controller,
      {int maxLines = 1}) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 10),
      child: TextField(
        controller: controller,
        maxLines: maxLines,
        decoration: InputDecoration(
          labelText: label,
          border: OutlineInputBorder(),
        ),
      ),
    );
  }
}
