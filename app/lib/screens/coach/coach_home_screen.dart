import 'package:flutter/material.dart';

import 'package:victoryreelsapp/models/coach.dart';
import 'package:victoryreelsapp/services/api_service.dart';
import 'coach_challenges_tab.dart';
import 'coach_review_screen.dart';
import 'coach_team_tab.dart';

/// The coach section: its own area, apart from the athlete app, for a gym's
/// coaches and admins only (the server enforces it; see api/coaching.py).
/// Reached from Profile → Coach section. Athletes never see any of this.
///
///   Reviews     one shared list of attempts to check, across the
///               challenges you run
///   Challenges  the challenges you run (admins: all at the gym); create one
///   Team        the gym's coaches and members; admins hand out roles
class CoachHomeScreen extends StatefulWidget {
  const CoachHomeScreen({super.key});

  /// The coach section's own look, so it never feels like the athlete app.
  static ThemeData theme(BuildContext context) => Theme.of(context).copyWith(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.teal),
        appBarTheme: AppBarTheme(
          backgroundColor: Colors.teal.shade800,
          foregroundColor: Colors.white,
        ),
      );

  @override
  State<CoachHomeScreen> createState() => _CoachHomeScreenState();
}

class _CoachHomeScreenState extends State<CoachHomeScreen> {
  int _tab = 0;
  CoachAccess? _access;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadAccess();
  }

  Future<void> _loadAccess() async {
    try {
      final access = CoachAccess.fromJson(await ApiService.fetchCoachMe());
      if (mounted) setState(() => _access = access);
    } catch (_) {
      if (mounted) setState(() => _error = "Couldn't open the coach section.");
    }
  }

  @override
  Widget build(BuildContext context) {
    final access = _access;
    final Widget body;
    if (_error != null) {
      body = Center(child: Text(_error!));
    } else if (access == null) {
      body = const Center(child: CircularProgressIndicator());
    } else if (!access.hasCoachAccess) {
      body = const Padding(
        padding: EdgeInsets.all(32),
        child: Center(
          child: Text(
            'The coach section is for gym coaches and admins. Ask your gym '
            'admin for coach access, or start your own gym from My Gym.',
            textAlign: TextAlign.center,
          ),
        ),
      );
    } else {
      body = IndexedStack(
        index: _tab,
        children: [
          const CoachReviewList(),
          CoachChallengesTab(access: access),
          CoachTeamTab(access: access),
        ],
      );
    }

    return Theme(
      data: CoachHomeScreen.theme(context),
      child: Scaffold(
        appBar: AppBar(
          leading: IconButton(
            tooltip: 'Back to the app',
            icon: const Icon(Icons.close),
            onPressed: () => Navigator.pop(context),
          ),
          title: const Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.sports),
              SizedBox(width: 8),
              Text('Coach'),
            ],
          ),
        ),
        body: body,
        bottomNavigationBar: access?.hasCoachAccess == true
            ? NavigationBar(
                selectedIndex: _tab,
                onDestinationSelected: (i) => setState(() => _tab = i),
                destinations: const [
                  NavigationDestination(
                      icon: Icon(Icons.fact_check_outlined), label: 'Reviews'),
                  NavigationDestination(
                      icon: Icon(Icons.emoji_events_outlined),
                      label: 'Challenges'),
                  NavigationDestination(
                      icon: Icon(Icons.groups_outlined), label: 'Team'),
                ],
              )
            : null,
      ),
    );
  }
}
