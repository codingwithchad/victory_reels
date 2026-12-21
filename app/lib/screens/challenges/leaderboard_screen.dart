import 'package:flutter/material.dart';
import '../../services/api_service.dart';

class LeaderboardScreen extends StatefulWidget {
  final String challengeId;

  /// When true, renders just the list (no Scaffold/AppBar) so it can live
  /// inside the challenge screen's Leaderboard tab.
  final bool embedded;

  const LeaderboardScreen({
    super.key,
    required this.challengeId,
    this.embedded = false,
  });

  @override
  State<LeaderboardScreen> createState() => _LeaderboardScreenState();
}

class _LeaderboardScreenState extends State<LeaderboardScreen> {
  List<Map<String, dynamic>> _leaderboard = [];

  /// Scores stay hidden until you've posted today (the server's rule).
  bool _locked = false;
  bool _isLoading = true;
  String? _errorMessage;

  @override
  void initState() {
    super.initState();
    _fetchLeaderboard();
  }

  Future<void> _fetchLeaderboard() async {
    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final results = await ApiService.getChallengeLeaderboard(widget.challengeId);
      setState(() {
        _leaderboard = results.map<Map<String, dynamic>>((entry) {
          return {
            'user_id': entry['user_id'],
            'name': entry['username'] ?? 'Unknown',
            // "42 reps" / "95 sec"; null when locked or nothing scored yet.
            'score': entry['score'],
            'rank': entry['rank'],
            'attempts': entry['attempts'],
          };
        }).toList();
        _locked = results.any((entry) => entry['locked'] == true);
        _isLoading = false;
      });
    } catch (e) {
      setState(() {
        _errorMessage = 'Failed to load leaderboard: $e';
        _isLoading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final body = _buildBody();
    if (widget.embedded) return body;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Leaderboard'),
        backgroundColor: Colors.blue.shade800,
      ),
      body: body,
    );
  }

  Widget _buildBody() {
    return _isLoading
          ? const Center(child: CircularProgressIndicator())
          : _errorMessage != null
              ? Center(
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Text(
                        _errorMessage!,
                        style: const TextStyle(color: Colors.red),
                        textAlign: TextAlign.center,
                      ),
                      const SizedBox(height: 10),
                      ElevatedButton(
                        onPressed: _fetchLeaderboard,
                        child: const Text('Retry'),
                      ),
                    ],
                  ),
                )
              : _leaderboard.isEmpty
                  ? Center(
                      child: Text('No participants yet.',
                          style: TextStyle(
                              color: widget.embedded
                                  ? Colors.white70
                                  : Colors.black87)),
                    )
                  : RefreshIndicator(
                      onRefresh: _fetchLeaderboard,
                      child: ListView.builder(
                        itemCount: _leaderboard.length + (_locked ? 1 : 0),
                        itemBuilder: (context, i) {
                          if (_locked && i == 0) {
                            return ListTile(
                              textColor:
                                  widget.embedded ? Colors.white70 : null,
                              iconColor:
                                  widget.embedded ? Colors.white70 : null,
                              leading: const Icon(Icons.lock_outline),
                              title: const Text(
                                  "Post today's attempt to see the scores."),
                            );
                          }
                          final index = _locked ? i - 1 : i;
                          final entry = _leaderboard[index];
                          final rank = entry['rank'] as int?;
                          final attempts = entry['attempts'] as int?;
                          return ListTile(
                            // Embedded tab sits on a black background.
                            textColor:
                                widget.embedded ? Colors.white : null,
                            leading: CircleAvatar(
                              backgroundColor: rank == null
                                  ? Colors.blueGrey
                                  : _getRankColor(rank - 1),
                              child: Text(
                                rank?.toString() ?? '–',
                                style: const TextStyle(
                                  color: Colors.white,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ),
                            title: Text(entry['name'] ?? ''),
                            subtitle: attempts == null || attempts == 0
                                ? null
                                : Text(
                                    'Best of $attempts attempt${attempts == 1 ? '' : 's'}',
                                    style: TextStyle(
                                        color: widget.embedded
                                            ? Colors.white54
                                            : Colors.black54)),
                            trailing: Text(
                              entry['score'] ?? (_locked ? '' : 'No score yet'),
                              style: const TextStyle(
                                fontWeight: FontWeight.bold,
                                fontSize: 16,
                              ),
                            ),
                          );
                        },
                      ),
                    );
  }

  Color _getRankColor(int index) {
    switch (index) {
      case 0:
        return Colors.amber; // Gold
      case 1:
        return Colors.grey; // Silver
      case 2:
        return Colors.brown; // Bronze
      default:
        return Colors.blue.shade800;
    }
  }
}
