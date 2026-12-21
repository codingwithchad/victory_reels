import 'package:flutter/material.dart';
import 'package:victoryreelsapp/screens/onboarding/welcome_screen.dart';
import 'package:victoryreelsapp/screens/challenges/browse_challenges_screen.dart';
import 'package:victoryreelsapp/screens/challenges/my_challenges_screen.dart';
import 'package:victoryreelsapp/screens/profile/profile_screen.dart';
import 'package:victoryreelsapp/widgets/navigation.dart';
import 'package:victoryreelsapp/services/api_service.dart';

class MainScreen extends StatefulWidget {
  final int initialIndex;
  const MainScreen({super.key, this.initialIndex = 0});

  @override
  State<MainScreen> createState() => _MainScreenState();
}

class _MainScreenState extends State<MainScreen> {
  late int _selectedIndex;
  int _pendingInviteCount = 0;
  int _unreadNotificationCount = 0;

  // The athlete app. Creating and running challenges lives in the coach
  // section (screens/coach/), reached from Profile by coaches only.
  late final List<Widget> _screens = [
    WelcomeScreen(onExplore: () => _onItemTapped(1)),
    const BrowseChallengesScreen(),
    const MyChallengesScreen(),
    const ProfileScreen(),
  ];

  @override
  void initState() {
    super.initState();
    _selectedIndex = widget.initialIndex;
    _loadInviteCount();
    _loadUnreadCount();
  }

  Future<void> _loadInviteCount() async {
    try {
      final invites = await ApiService.fetchPendingInvites();
      if (mounted) setState(() => _pendingInviteCount = invites.length);
    } catch (_) {}
  }

  Future<void> _loadUnreadCount() async {
    try {
      final data = await ApiService.fetchNotifications();
      if (mounted) {
        setState(() => _unreadNotificationCount = (data['unread_count'] as int? ?? 0));
      }
    } catch (_) {}
  }

  void _onItemTapped(int index) {
    setState(() => _selectedIndex = index);
    if (index == 2) _loadInviteCount();
  }

  void _onNotificationsTapped() async {
    // Mark all read and refresh badge
    await ApiService.markAllNotificationsRead();
    if (mounted) setState(() => _unreadNotificationCount = 0);
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('All notifications marked as read.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: false,
        title: const Text('Victory Reels'),
        backgroundColor: Colors.blue.shade800,
        actions: [
          Stack(
            alignment: Alignment.center,
            children: [
              IconButton(
                icon: const Icon(Icons.notifications_active_outlined),
                onPressed: _onNotificationsTapped,
              ),
              if (_unreadNotificationCount > 0)
                Positioned(
                  right: 6,
                  top: 6,
                  child: Container(
                    padding: const EdgeInsets.all(3),
                    decoration: const BoxDecoration(
                      color: Colors.red,
                      shape: BoxShape.circle,
                    ),
                    constraints: const BoxConstraints(minWidth: 16, minHeight: 16),
                    child: Text(
                      _unreadNotificationCount > 9 ? '9+' : '$_unreadNotificationCount',
                      style: const TextStyle(
                          color: Colors.white, fontSize: 9, fontWeight: FontWeight.bold),
                      textAlign: TextAlign.center,
                    ),
                  ),
                ),
            ],
          ),
        ],
      ),
      body: _screens[_selectedIndex],
      bottomNavigationBar: MainNavigation(
        selectedIndex: _selectedIndex,
        onItemTapped: _onItemTapped,
        pendingInviteCount: _pendingInviteCount,
      ),
    );
  }
}
