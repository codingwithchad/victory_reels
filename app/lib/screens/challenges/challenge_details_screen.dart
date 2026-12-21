import 'package:flutter/material.dart';
import 'package:victoryreelsapp/services/api_service.dart';
import 'package:victoryreelsapp/screens/challenges/leaderboard_screen.dart';
import 'package:victoryreelsapp/screens/challenges/victory_reel_recording_screen.dart';
import 'package:victoryreelsapp/screens/challenges/victory_reel_feed_screen.dart';
import 'package:victoryreelsapp/services/depth_standard.dart';
import 'package:victoryreelsapp/widgets/challenge/demo_video.dart';

/// The older type-in rep log (with its own streak and total) is hidden: a
/// challenge's score comes from posted attempts, and two totals that disagree
/// are confusing. The API behind it is unchanged.
const bool _showManualRepLog = false;

class ChallengeDetailsScreen extends StatefulWidget {
  final String challengeId;
  final String challengeTitle;

  const ChallengeDetailsScreen({
    super.key,
    required this.challengeId,
    required this.challengeTitle,
  });

  @override
  State<ChallengeDetailsScreen> createState() => _ChallengeDetailsScreenState();
}

class _ChallengeDetailsScreenState extends State<ChallengeDetailsScreen> {
  bool isLoading = true;
  String? errorMessage;
  Map<String, dynamic>? challengeDetails;
  bool isParticipant = false;

  /// The coach's demo videos (one per movement), watchable every day.
  List<ChallengeDemo> _demos = [];

  String? get _movement => challengeDetails?['challenge_type']?.toString();
  ChallengeDemo? get _demo => ChallengeDemo.find(_demos, _movement);

  // Rep logging
  Map<String, dynamic>? _progress;
  final TextEditingController _repsController = TextEditingController();
  bool _loggingReps = false;

  @override
  void dispose() {
    _repsController.dispose();
    super.dispose();
  }

  @override
  void initState() {
    super.initState();
    _loadChallengeDetails();
  }

  Future<void> _loadChallengeDetails() async {
    setState(() {
      isLoading = true;
      errorMessage = null;
    });

    try {
      final details = await ApiService.getChallengeDetails(widget.challengeId);
      setState(() {
        challengeDetails = details;
        isParticipant = details['is_participant'] == true;
        _demos = ChallengeDemo.listFrom(details['demos']);
        isLoading = false;
      });
      if (details['is_participant'] == true) _loadProgress();
    } catch (e) {
      setState(() {
        errorMessage = 'Failed to load challenge details. Please try again.';
        isLoading = false;
      });
    }
  }

  Future<void> _loadProgress() async {
    try {
      final p = await ApiService.fetchMyProgress(widget.challengeId);
      if (mounted) setState(() => _progress = p);
    } catch (_) {}
  }

  Future<void> _submitReps() async {
    final reps = int.tryParse(_repsController.text);
    if (reps == null || reps <= 0) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Enter a valid rep count.')),
      );
      return;
    }
    setState(() => _loggingReps = true);
    try {
      await ApiService.logReps(
          challengeId: widget.challengeId, repsCompleted: reps);
      _repsController.clear();
      await _loadProgress();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('$reps reps logged! 🔥')),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to log reps: $e')),
        );
      }
    } finally {
      if (mounted) setState(() => _loggingReps = false);
    }
  }

  Future<void> _joinChallenge() async {
    if (challengeDetails == null) return;
    try {
      await ApiService.joinChallenge(widget.challengeId);
      await _loadChallengeDetails();
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('You have joined the challenge!')),
      );
    } catch (e) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Failed to join challenge: $e')),
      );
    }
  }

  void _goToVictoryReels() {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => VictoryReelFeedScreen(
          challengeId: widget.challengeId,
        ),
      ),
    );
  }

  void _onRecordAttempt() {
    // attempt_seconds = creator-set recording window (NOT `duration`, which is days)
    final attemptSeconds = challengeDetails?['attempt_seconds'];
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => VictoryReelRecordingScreen(
          challengeId: widget.challengeId,
          challengeTitle: widget.challengeTitle,
          exerciseType: challengeDetails?['challenge_type']?.toString(),
          recordingSeconds:
              attemptSeconds is int && attemptSeconds > 0 ? attemptSeconds : 20,
          depthAngle: challengeDetails?['depth_angle'] as int?,
          demo: _demo,
        ),
      ),
    );
  }

  void _onJoinChallengePressed() async {
    await _joinChallenge();
  }

  Widget _progressSummaryWidget() => _ProgressSummary(progress: _progress!);

  Widget _detailsRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6.0),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('$label:', style: const TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(width: 8),
          Expanded(
            child: Text(value, style: const TextStyle(color: Colors.black87)),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    if (isLoading) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }

    if (errorMessage != null) {
      return Scaffold(
        body: Center(
          child: Text(errorMessage!, style: const TextStyle(color: Colors.red)),
        ),
      );
    }

    final details = challengeDetails!;
    final imageUrl = details['image']?.toString();
    final participantsCount = details['participants_count'] ?? 0;
    final challengeType = details['challenge_type']?.toString() ?? 'N/A';
    final startDate = details['start_date']?.toString() ?? 'N/A';
    final endDate = details['end_date']?.toString() ?? 'N/A';
    final duration = details['duration'] ?? 'N/A';
    final difficulty = details['difficulty']?.toString() ?? 'N/A';
    final maxParticipants = details['max_participants'] ?? 0;
    final createdByUsername = details['created_by_username']?.toString();
    final participantsDisplay = maxParticipants > 0
        ? '$participantsCount / $maxParticipants'
        : '$participantsCount';

    return Scaffold(
      appBar: AppBar(
        title: Text(widget.challengeTitle),
        centerTitle: true,
      ),
      body: ListView(
        // Keep the last button clear of the phone's navigation bar.
        padding: EdgeInsets.only(
            bottom: MediaQuery.of(context).padding.bottom + 16),
        children: [
          // Image
          SizedBox(
            height: 220,
            width: double.infinity,
            // No picture set: a plain banner, drawn here (nothing fetched
            // from another site).
            child: imageUrl == null
                ? Container(
                    color: Colors.blue.shade800,
                    child: const Center(
                      child: Icon(Icons.fitness_center,
                          size: 72, color: Colors.white70),
                    ),
                  )
                : Image.network(
                    imageUrl,
                    fit: BoxFit.cover,
                    errorBuilder: (_, __, ___) => Container(
                      color: Colors.grey.shade400,
                      child: const Center(
                        child: Icon(Icons.broken_image, size: 60),
                      ),
                    ),
                  ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  widget.challengeTitle,
                  style: const TextStyle(
                    fontSize: 24,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 4),
                Text('$participantsDisplay participants',
                    style:
                        TextStyle(fontSize: 14, color: Colors.grey.shade600)),
                if (createdByUsername != null)
                  Text('by @$createdByUsername',
                      style: const TextStyle(color: Colors.grey)),
                const SizedBox(height: 20),
                _detailsRow('Challenge Type', challengeType),
                _detailsRow(
                    'Score',
                    challengeType == 'Plank'
                        ? 'Longest hold, in seconds'
                        : 'Most reps in one attempt'),
                _detailsRow('Start Date', startDate),
                _detailsRow('End Date', endDate),
                _detailsRow('Duration', '$duration days'),
                _detailsRow('Attempt Length',
                    '${details['attempt_seconds'] ?? 20} seconds'),
                _detailsRow('Difficulty', difficulty),
                if (DepthStandard.forMovement(challengeType) case final std?)
                  _detailsRow(
                      'Depth standard',
                      std.describe(
                          std.effectiveAngle(details['depth_angle'] as int?))),


                // ── Rep logging (participants only) ──────────────────────
                if (isParticipant && _showManualRepLog) ...[
                  const SizedBox(height: 28),
                  const Divider(),
                  const SizedBox(height: 12),

                  // Streak + total
                  if (_progress != null) _ProgressSummary(progress: _progress!),

                  const SizedBox(height: 16),

                  // Log today's reps
                  Row(
                    children: [
                      Expanded(
                        child: TextField(
                          controller: _repsController,
                          keyboardType: TextInputType.number,
                          decoration: const InputDecoration(
                            labelText: "Today's reps",
                            border: OutlineInputBorder(),
                            contentPadding: EdgeInsets.symmetric(
                                horizontal: 12, vertical: 10),
                          ),
                        ),
                      ),
                      const SizedBox(width: 10),
                      ElevatedButton(
                        onPressed: _loggingReps ? null : _submitReps,
                        style: ElevatedButton.styleFrom(
                          backgroundColor: Colors.green,
                          foregroundColor: Colors.white,
                          minimumSize: const Size(80, 48),
                        ),
                        child: _loggingReps
                            ? const SizedBox(
                                width: 18,
                                height: 18,
                                child: CircularProgressIndicator(
                                    strokeWidth: 2, color: Colors.white))
                            : const Text('Log'),
                      ),
                    ],
                  ),

                  // Recent log history (last 7 entries)
                  if (_progress != null &&
                      (_progress!['logs'] as List).isNotEmpty) ...[
                    const SizedBox(height: 16),
                    const Text('Recent activity',
                        style: TextStyle(
                            fontWeight: FontWeight.bold, fontSize: 14)),
                    const SizedBox(height: 8),
                    ...((_progress!['logs'] as List).take(7).map((log) {
                      return Padding(
                        padding: const EdgeInsets.symmetric(vertical: 3),
                        child: Row(
                          children: [
                            Text(log['logged_at'].toString(),
                                style: TextStyle(
                                    color: Colors.grey.shade600, fontSize: 13)),
                            const Spacer(),
                            Text(
                              '${log['reps_completed']} reps',
                              style: const TextStyle(
                                  fontWeight: FontWeight.w600, fontSize: 13),
                            ),
                          ],
                        ),
                      );
                    })),
                  ],
                  const SizedBox(height: 16),
                  const Divider(),
                ],

                const SizedBox(height: 16),
                if (_demo != null) ...[
                  WatchDemoButton(demo: _demo),
                  const SizedBox(height: 12),
                ],
                ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.deepPurple,
                    foregroundColor: Colors.white,
                    minimumSize: const Size.fromHeight(48),
                  ),
                  icon: const Icon(Icons.slow_motion_video),
                  label: const Text('View Victory Reels'),
                  onPressed: _goToVictoryReels,
                ),
                const SizedBox(height: 12),
                ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: isParticipant ? Colors.red : Colors.blue,
                    foregroundColor: Colors.white,
                    minimumSize: const Size.fromHeight(48),
                  ),
                  icon: Icon(
                      isParticipant ? Icons.videocam : Icons.person_add_alt),
                  label: Text(
                      isParticipant ? 'Record Your Attempt' : 'Join Challenge'),
                  onPressed: isParticipant
                      ? _onRecordAttempt
                      : _onJoinChallengePressed,
                ),
                const SizedBox(height: 12),
                OutlinedButton(
                  onPressed: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (_) => LeaderboardScreen(
                          challengeId: widget.challengeId,
                        ),
                      ),
                    );
                  },
                  style: OutlinedButton.styleFrom(
                    side: BorderSide(color: Colors.grey.shade400),
                    minimumSize: const Size.fromHeight(48),
                  ),
                  child: const Text('Leaderboard'),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _ProgressSummary extends StatelessWidget {
  final Map<String, dynamic> progress;
  const _ProgressSummary({required this.progress});

  @override
  Widget build(BuildContext context) {
    final streak = progress['streak'] as int? ?? 0;
    final totalReps = progress['total_reps'] as int? ?? 0;
    final dailyGoal = progress['daily_reps_required'] as int?;

    return Row(
      children: [
        _StatChip(
          label: 'Streak',
          value: '$streak day${streak == 1 ? '' : 's'}',
          icon: '🔥',
          highlight: streak > 0,
        ),
        const SizedBox(width: 12),
        _StatChip(
          label: 'Total reps',
          value: '$totalReps',
          icon: '💪',
        ),
        if (dailyGoal != null) ...[
          const SizedBox(width: 12),
          _StatChip(
            label: 'Daily goal',
            value: '$dailyGoal',
            icon: '🎯',
          ),
        ],
      ],
    );
  }
}

class _StatChip extends StatelessWidget {
  final String label;
  final String value;
  final String icon;
  final bool highlight;

  const _StatChip({
    required this.label,
    required this.value,
    required this.icon,
    this.highlight = false,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
      decoration: BoxDecoration(
        color: highlight ? Colors.orange.shade50 : Colors.grey.shade100,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(
          color: highlight ? Colors.orange.shade200 : Colors.grey.shade300,
        ),
      ),
      child: Column(
        children: [
          Text(icon, style: const TextStyle(fontSize: 18)),
          const SizedBox(height: 2),
          Text(value,
              style:
                  const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
          Text(label,
              style: TextStyle(fontSize: 11, color: Colors.grey.shade600)),
        ],
      ),
    );
  }
}
