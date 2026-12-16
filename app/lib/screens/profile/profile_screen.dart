import 'package:flutter/material.dart';
import 'package:victoryreelsapp/screens/profile/personal_information_screen.dart';
import 'package:victoryreelsapp/screens/profile/account_settings_screen.dart';
import 'package:victoryreelsapp/screens/settings/recording_settings_screen.dart';
import 'package:victoryreelsapp/screens/profile/get_help_screen.dart';
import 'package:victoryreelsapp/screens/gym/gym_feed_screen.dart';
import 'package:victoryreelsapp/screens/coach/coach_home_screen.dart';
import 'package:victoryreelsapp/services/api_service.dart';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  _ProfileScreenState createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  String? _userName;
  String? _userHandle;
  String? _bio;
  String? _profilePicture;
  bool _isLoading = true;
  String? _errorMessage;

  /// Only gym coaches and admins see the way into the coach section.
  bool _hasCoachAccess = false;

  @override
  void initState() {
    super.initState();
    _loadUserProfile();
    _loadCoachAccess();
  }

  Future<void> _loadCoachAccess() async {
    try {
      final me = await ApiService.fetchCoachMe();
      if (mounted) {
        setState(() => _hasCoachAccess = me['has_coach_access'] == true);
      }
    } catch (_) {
      // No coach section if we can't tell; the server guards it anyway.
    }
  }

  Future<void> _loadUserProfile() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });
    try {
      final userProfile = await ApiService.fetchUserProfile();
      setState(() {
        _userName = userProfile['first_name'];
        _userHandle = userProfile['username'];
        _bio = userProfile['bio'];
        _profilePicture = userProfile['profile_picture']?.toString();
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _errorMessage = 'Failed to load profile. Please try again.';
        _isLoading = false;
      });
    }
  }

  void _showComingSoon(String feature) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('$feature — coming soon!')),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (_isLoading) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }

    if (_errorMessage != null) {
      return Scaffold(
        appBar: AppBar(title: const Text('My Profile')),
        body: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(_errorMessage!, style: const TextStyle(color: Colors.red)),
              const SizedBox(height: 12),
              ElevatedButton.icon(
                onPressed: _loadUserProfile,
                icon: const Icon(Icons.refresh),
                label: const Text('Retry'),
              ),
            ],
          ),
        ),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('My Profile'),
        backgroundColor: Colors.white,
        elevation: 0,
        titleTextStyle: const TextStyle(
          color: Colors.black,
          fontSize: 24,
          fontWeight: FontWeight.bold,
        ),
        iconTheme: const IconThemeData(color: Colors.black),
        centerTitle: true,
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 20.0, vertical: 10.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                ClipRRect(
                  borderRadius: BorderRadius.circular(10),
                  child: _profilePicture != null &&
                          _profilePicture!.startsWith('http')
                      ? Image.network(
                          _profilePicture!,
                          width: 80,
                          height: 80,
                          fit: BoxFit.cover,
                          errorBuilder: (_, __, ___) => _avatarPlaceholder(),
                        )
                      : _avatarPlaceholder(),
                ),
                const SizedBox(width: 15),
                Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      _userName ?? '',
                      style: const TextStyle(
                        fontSize: 20,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    const SizedBox(height: 5),
                    Text(
                      _userHandle != null ? '@$_userHandle' : '',
                      style: const TextStyle(fontSize: 16, color: Colors.grey),
                    ),
                  ],
                ),
              ],
            ),
            const SizedBox(height: 15),
            Text(
              _bio ?? '',
              style: const TextStyle(fontSize: 16, color: Colors.grey),
            ),
            const SizedBox(height: 30),
            _buildSettingsOption(
              context,
              icon: Icons.person_outline,
              label: 'Edit Personal Information',
              onTap: () => Navigator.push(
                context,
                MaterialPageRoute(
                  builder: (_) => const PersonalInformationScreen(),
                ),
              ),
            ),
            _buildSettingsOption(
              context,
              icon: Icons.settings_outlined,
              label: 'Account Settings',
              onTap: () => Navigator.push(
                context,
                MaterialPageRoute(
                  builder: (_) => const AccountSettingsScreen(),
                ),
              ),
            ),
            _buildSettingsOption(
              context,
              icon: Icons.videocam_outlined,
              label: 'Recording',
              onTap: () => Navigator.push(
                context,
                MaterialPageRoute(
                  builder: (_) => const RecordingSettingsScreen(),
                ),
              ),
            ),
            // 'Friends & Sharing' hidden — the gym is the social boundary.
            _buildSettingsOption(
              context,
              icon: Icons.group_outlined,
              label: 'My Gym',
              // Starting a gym makes you its admin, which opens the coach
              // section: check again on the way back.
              onTap: () => Navigator.push(
                context,
                MaterialPageRoute(builder: (_) => const GymFeedScreen()),
              ).then((_) => _loadCoachAccess()),
            ),
            if (_hasCoachAccess)
              _buildSettingsOption(
                context,
                icon: Icons.sports,
                label: 'Coach section',
                onTap: () => Navigator.push(
                  context,
                  MaterialPageRoute(builder: (_) => const CoachHomeScreen()),
                ),
              ),
            _buildSettingsOption(
              context,
              icon: Icons.lock_outline,
              label: 'Privacy Settings',
              onTap: () => _showComingSoon('Privacy Settings'),
            ),
            _buildSettingsOption(
              context,
              icon: Icons.help_outline,
              label: 'Help & Support',
              onTap: () => Navigator.push(
                context,
                MaterialPageRoute(builder: (_) => const GetHelpScreen()),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _avatarPlaceholder() {
    return Container(
      width: 80,
      height: 80,
      color: Colors.grey.shade300,
      child: const Icon(Icons.person, size: 48, color: Colors.white),
    );
  }

  Widget _buildSettingsOption(
    BuildContext context, {
    required IconData icon,
    required String label,
    required VoidCallback onTap,
  }) {
    return Column(
      children: [
        ListTile(
          leading: Icon(icon, color: Colors.blue),
          title: Text(label, style: const TextStyle(fontSize: 18)),
          trailing: const Icon(Icons.chevron_right, color: Colors.grey),
          onTap: onTap,
        ),
        const Divider(),
      ],
    );
  }
}
