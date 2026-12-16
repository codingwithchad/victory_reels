import 'package:flutter/material.dart';

import 'package:victoryreelsapp/models/coach.dart';
import 'package:victoryreelsapp/services/api_service.dart';
import 'coach_challenge_screen.dart';
import 'create_challenge_screen.dart';

/// The challenges you run (admins: every challenge at their gyms), with how
/// many attempts are waiting for review. Creating a challenge starts here.
class CoachChallengesTab extends StatefulWidget {
  final CoachAccess access;
  const CoachChallengesTab({super.key, required this.access});

  @override
  State<CoachChallengesTab> createState() => _CoachChallengesTabState();
}

class _CoachChallengesTabState extends State<CoachChallengesTab> {
  bool _loading = true;
  String? _error;
  List<Map<String, dynamic>> _challenges = [];
  int _page = 1;
  bool _hasMore = false;
  bool _loadingMore = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data = await ApiService.fetchCoachChallenges();
      if (!mounted) return;
      setState(() {
        _challenges = List<Map<String, dynamic>>.from(data['results'] ?? []);
        _page = 1;
        _hasMore = data['next'] != null;
        _loading = false;
      });
    } catch (_) {
      if (mounted) {
        setState(() {
          _error = "Couldn't load challenges. Pull down to try again.";
          _loading = false;
        });
      }
    }
  }

  Future<void> _loadMore() async {
    if (_loadingMore || !_hasMore) return;
    setState(() => _loadingMore = true);
    try {
      final data = await ApiService.fetchCoachChallenges(page: _page + 1);
      if (!mounted) return;
      setState(() {
        _challenges = [
          ..._challenges,
          ...List<Map<String, dynamic>>.from(data['results'] ?? []),
        ];
        _page++;
        _hasMore = data['next'] != null;
      });
    } catch (_) {
    } finally {
      if (mounted) setState(() => _loadingMore = false);
    }
  }

  Future<void> _create() async {
    await Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => Theme(
          data: Theme.of(context),
          child: CreateChallengeScreen(access: widget.access),
        ),
      ),
    );
    _load();
  }

  Future<void> _open(Map<String, dynamic> c) async {
    await Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => Theme(
          data: Theme.of(context),
          child: CoachChallengeScreen(
            challengeId: c['id'].toString(),
            access: widget.access,
          ),
        ),
      ),
    );
    _load();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      floatingActionButton: FloatingActionButton.extended(
        key: const ValueKey('coach-new-challenge'),
        onPressed: _create,
        icon: const Icon(Icons.add),
        label: const Text('New challenge'),
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: _loading
            ? const Center(child: CircularProgressIndicator())
            : _error != null || _challenges.isEmpty
                ? ListView(children: [
                    Padding(
                      padding: const EdgeInsets.all(32),
                      child: Text(
                        _error ??
                            "You're not running any challenges yet. Create "
                                'one, or ask a gym admin to add you to one.',
                        textAlign: TextAlign.center,
                        style: const TextStyle(fontSize: 16),
                      ),
                    )
                  ])
                : ListView.separated(
                    padding: const EdgeInsets.only(bottom: 88),
                    itemCount: _challenges.length + (_hasMore ? 1 : 0),
                    separatorBuilder: (_, __) => const Divider(height: 1),
                    itemBuilder: (_, i) {
                      if (i == _challenges.length) {
                        return Padding(
                          padding: const EdgeInsets.all(16),
                          child: Center(
                            child: _loadingMore
                                ? const CircularProgressIndicator()
                                : TextButton(
                                    onPressed: _loadMore,
                                    child: const Text('Load more')),
                          ),
                        );
                      }
                      final c = _challenges[i];
                      final flagged = c['flagged_count'] as int? ?? 0;
                      final coaches = (c['coaches'] as List? ?? [])
                          .map((x) => '@${x['username']}')
                          .join(', ');
                      return ListTile(
                        onTap: () => _open(c),
                        title: Text(c['title']?.toString() ?? '',
                            style:
                                const TextStyle(fontWeight: FontWeight.bold)),
                        subtitle: Text(
                          '${c['challenge_type']} · ${c['participants_count'] ?? 0} athletes'
                          ' · ${c['start_date']} to ${c['end_date']}'
                          '${coaches.isEmpty ? '' : '\nCoaches: $coaches'}',
                        ),
                        isThreeLine: coaches.isNotEmpty,
                        trailing: flagged > 0
                            ? Badge(
                                label: Text('$flagged'),
                                child: const Icon(Icons.fact_check_outlined),
                              )
                            : const Icon(Icons.chevron_right),
                      );
                    },
                  ),
      ),
    );
  }
}
