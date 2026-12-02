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
            'score': entry['score'] ?? '0 pts',
          };
        }).toList();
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
                        itemCount: _leaderboard.length,
                        itemBuilder: (context, index) {
                          final entry = _leaderboard[index];
                          return ListTile(
                            // Embedded tab sits on a black background.
                            textColor:
                                widget.embedded ? Colors.white : null,
                            leading: CircleAvatar(
                              backgroundColor: _getRankColor(index),
                              child: Text(
                                '${index + 1}',
                                style: const TextStyle(
                                  color: Colors.white,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ),
                            title: Text(entry['name'] ?? ''),
                            trailing: Text(
                              entry['score'] ?? '',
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
