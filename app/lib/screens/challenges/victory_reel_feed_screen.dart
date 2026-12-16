import 'package:flutter/material.dart';
import 'package:video_player/video_player.dart';
import 'package:victoryreelsapp/services/api_service.dart';
import 'package:victoryreelsapp/screens/challenges/leaderboard_screen.dart';
// Modular video widget
import 'package:victoryreelsapp/models/victory_reel.dart';

class VictoryReelFeedScreen extends StatefulWidget {
  final String challengeId;

  const VictoryReelFeedScreen({super.key, required this.challengeId});

  @override
  State<VictoryReelFeedScreen> createState() => _VictoryReelFeedScreenState();
}

class _VictoryReelFeedScreenState extends State<VictoryReelFeedScreen> {
  late Future<List<VictoryReel>> _victoryReelsFuture;

  @override
  void initState() {
    super.initState();
    _victoryReelsFuture = ApiService.fetchVictoryReels(widget.challengeId).then(
      (data) => data.map((e) => VictoryReel.fromJson(e)).toList(),
    );
  }

  Widget _reelsTab() {
    return FutureBuilder<List<VictoryReel>>(
      future: _victoryReelsFuture,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Center(child: CircularProgressIndicator());
        }
        if (snapshot.hasError) {
          return Center(
              child: Text("Failed to load reels. Please try again.",
                  style: TextStyle(color: Colors.red)));
        }
        final reels = snapshot.data ?? [];
        if (reels.isEmpty) {
          return Center(
            child: Text(
              "No victory reels yet.\nBe the first to upload!",
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 20, color: Colors.grey[600]),
            ),
          );
        }
        return PageView.builder(
          scrollDirection: Axis.vertical,
          itemCount: reels.length,
          itemBuilder: (context, index) {
            final reel = reels[index];
            return VictoryReelCard(reel: reel);
          },
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    return DefaultTabController(
      length: 3,
      child: Scaffold(
        backgroundColor: Colors.black,
        appBar: AppBar(
          title: Text('Victory Reels',
              style: TextStyle(fontWeight: FontWeight.bold)),
          bottom: const TabBar(
            indicatorColor: Colors.amber,
            labelColor: Colors.amber,
            tabs: [
              Tab(icon: Icon(Icons.video_collection), text: 'Reels'),
              Tab(icon: Icon(Icons.leaderboard), text: 'Leaderboard'),
              Tab(icon: Icon(Icons.insights), text: 'My Stats'),
            ],
          ),
        ),
        body: TabBarView(
          children: [
            _reelsTab(),
            LeaderboardScreen(challengeId: widget.challengeId, embedded: true),
            MyStatsTab(challengeId: widget.challengeId),
          ],
        ),
      ),
    );
  }
}

/// "My Stats" tab: the athlete's own numbers for this challenge, built from
/// their rep logs — streak, reps this week, reps this challenge.
class MyStatsTab extends StatefulWidget {
  final String challengeId;

  const MyStatsTab({super.key, required this.challengeId});

  @override
  State<MyStatsTab> createState() => _MyStatsTabState();
}

class _MyStatsTabState extends State<MyStatsTab> {
  late Future<Map<String, dynamic>> _progressFuture;

  @override
  void initState() {
    super.initState();
    _progressFuture = ApiService.fetchMyProgress(widget.challengeId);
  }

  int _repsThisWeek(List<dynamic> logs) {
    final cutoff = DateTime.now().subtract(const Duration(days: 7));
    var total = 0;
    for (final log in logs) {
      final logged = DateTime.tryParse(log['logged_at']?.toString() ?? '');
      if (logged != null && logged.isAfter(cutoff)) {
        total += (log['reps_completed'] as num?)?.toInt() ?? 0;
      }
    }
    return total;
  }

  Widget _statCard(String label, String value, IconData icon, Color color) {
    return Card(
      color: Colors.grey.shade900,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            Icon(icon, color: color, size: 32),
            const SizedBox(width: 16),
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(value,
                    style: TextStyle(
                        color: color,
                        fontSize: 26,
                        fontWeight: FontWeight.bold)),
                Text(label,
                    style:
                        const TextStyle(color: Colors.white70, fontSize: 13)),
              ],
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<Map<String, dynamic>>(
      future: _progressFuture,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Center(child: CircularProgressIndicator());
        }
        if (snapshot.hasError) {
          return const Center(
            child: Text('Could not load your stats.',
                style: TextStyle(color: Colors.red)),
          );
        }
        final data = snapshot.data ?? {};
        final logs = data['logs'] as List<dynamic>? ?? [];
        final totalReps = (data['total_reps'] as num?)?.toInt() ?? 0;
        final streak = (data['streak'] as num?)?.toInt() ?? 0;
        final dailyTarget = (data['daily_reps_required'] as num?)?.toInt();

        return ListView(
          padding: const EdgeInsets.all(16),
          children: [
            _statCard('Day streak', '$streak', Icons.local_fire_department,
                Colors.orangeAccent),
            _statCard('Reps this week', '${_repsThisWeek(logs)}',
                Icons.date_range, Colors.greenAccent),
            _statCard('Reps this challenge', '$totalReps',
                Icons.fitness_center, Colors.amber),
            if (dailyTarget != null)
              _statCard('Daily target', '$dailyTarget', Icons.flag,
                  Colors.lightBlueAccent),
            const SizedBox(height: 16),
            if (logs.isNotEmpty)
              const Padding(
                padding: EdgeInsets.only(bottom: 8),
                child: Text('Recent days',
                    style: TextStyle(
                        color: Colors.white,
                        fontSize: 18,
                        fontWeight: FontWeight.bold)),
              ),
            ...logs.take(7).map((log) => ListTile(
                  dense: true,
                  leading:
                      const Icon(Icons.check_circle, color: Colors.greenAccent),
                  title: Text(log['logged_at']?.toString() ?? '',
                      style: const TextStyle(color: Colors.white)),
                  trailing: Text('${log['reps_completed']} reps',
                      style: const TextStyle(
                          color: Colors.amber, fontWeight: FontWeight.bold)),
                )),
          ],
        );
      },
    );
  }
}

// --- Modular Widget ---
class VictoryReelCard extends StatefulWidget {
  final VictoryReel reel;

  const VictoryReelCard({super.key, required this.reel});

  @override
  State<VictoryReelCard> createState() => _VictoryReelCardState();
}

class _VictoryReelCardState extends State<VictoryReelCard> {
  late VideoPlayerController _controller;

  /// Reels default to fast playback (nobody wants to watch a plank in real
  /// time). Coaches/judges can tap the speed button to drop to 1x and check
  /// form.
  static const double fastSpeed = 2.0;
  double _playbackSpeed = fastSpeed;

  /// Reps completed so far at the current playback position — animates the
  /// count ticking up in sync with the video (position-based, so it stays
  /// correct at 2x). Driven by [VictoryReel.repTimestamps].
  int _playbackCount = 0;

  /// Locked reels are never fetched — there's nothing to play until the
  /// viewer posts their own attempt today.
  bool get _hasVideo => !widget.reel.isLocked && widget.reel.videoUrl.isNotEmpty;

  @override
  void initState() {
    super.initState();
    if (!_hasVideo) return;
    _controller = VideoPlayerController.network(widget.reel.videoUrl)
      ..initialize().then((_) {
        if (!mounted) return;
        setState(() {});
        _controller.setPlaybackSpeed(_playbackSpeed);
        _controller.play();
        _controller.setLooping(true);
      });
    if (widget.reel.repTimestamps.isNotEmpty) {
      _controller.addListener(_syncPlaybackCount);
    }
  }

  void _syncPlaybackCount() {
    if (!_controller.value.isInitialized) return;
    final ts = widget.reel.repTimestamps;
    final pos = _controller.value.position.inMilliseconds / 1000.0;
    var count = 0;
    while (count < ts.length && ts[count] <= pos) {
      count++;
    }
    // Resets to 0 automatically when the loop restarts.
    if (count != _playbackCount && mounted) {
      setState(() => _playbackCount = count);
    }
  }

  void _toggleSpeed() {
    setState(() {
      _playbackSpeed = _playbackSpeed == fastSpeed ? 1.0 : fastSpeed;
    });
    _controller.setPlaybackSpeed(_playbackSpeed);
  }

  @override
  void dispose() {
    if (_hasVideo) {
      _controller.removeListener(_syncPlaybackCount);
      _controller.dispose();
    }
    super.dispose();
  }

  /// Big count that pops as each rep completes during playback.
  Widget _playbackCounter() {
    return Positioned(
      top: 24,
      left: 16,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 8),
        decoration: BoxDecoration(
          color: Colors.black.withOpacity(0.5),
          borderRadius: BorderRadius.circular(24),
          border: Border.all(color: Colors.white38),
        ),
        child: AnimatedSwitcher(
          duration: const Duration(milliseconds: 250),
          transitionBuilder: (child, animation) => ScaleTransition(
            scale: Tween<double>(begin: 1.6, end: 1.0).animate(
              CurvedAnimation(parent: animation, curve: Curves.easeOutBack),
            ),
            child: child,
          ),
          child: Text(
            '$_playbackCount',
            key: ValueKey(_playbackCount),
            style: const TextStyle(
              color: Colors.greenAccent,
              fontSize: 36,
              fontWeight: FontWeight.bold,
              shadows: [
                Shadow(offset: Offset(1, 1), blurRadius: 8, color: Colors.black),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _captionSection(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
      decoration: BoxDecoration(
        color: Colors.black.withOpacity(0.4),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(widget.reel.user,
              style: const TextStyle(
                  fontWeight: FontWeight.bold,
                  color: Colors.amber,
                  fontSize: 18)),
          if (widget.reel.claimedReps != null ||
              widget.reel.detectedReps != null)
            Padding(
              padding: const EdgeInsets.only(top: 4.0),
              child: Row(
                children: [
                  const Icon(Icons.fitness_center,
                      color: Colors.greenAccent, size: 16),
                  const SizedBox(width: 6),
                  // Athlete's claimed count leads; auto count shown alongside
                  // when it differs so judges can spot discrepancies.
                  Text(
                    widget.reel.claimedReps != null
                        ? 'Count: ${widget.reel.claimedReps}'
                        : 'Auto count: ${widget.reel.detectedReps}',
                    style: const TextStyle(
                        color: Colors.greenAccent,
                        fontWeight: FontWeight.bold,
                        fontSize: 14),
                  ),
                  if (widget.reel.claimedReps != null &&
                      widget.reel.detectedReps != null &&
                      widget.reel.claimedReps != widget.reel.detectedReps)
                    Padding(
                      padding: const EdgeInsets.only(left: 6.0),
                      child: Text(
                        '(auto: ${widget.reel.detectedReps})',
                        style: const TextStyle(
                            color: Colors.white70, fontSize: 12),
                      ),
                    ),
                ],
              ),
            ),
          // The coach's ruling, once they've watched it.
          if (widget.reel.isReviewed)
            Padding(
              padding: const EdgeInsets.only(top: 4.0),
              child: Row(
                children: [
                  const Icon(Icons.verified, color: Colors.lightBlueAccent, size: 16),
                  const SizedBox(width: 6),
                  Flexible(
                    child: Text(
                      'Coach counted ${widget.reel.verifiedReps}'
                      '${widget.reel.reviewNote != null ? ' · ${widget.reel.reviewNote}' : ''}',
                      style: const TextStyle(
                          color: Colors.lightBlueAccent,
                          fontWeight: FontWeight.bold,
                          fontSize: 14),
                    ),
                  ),
                ],
              ),
            ),
          if (widget.reel.caption != null && widget.reel.caption!.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: 4.0),
              child: Text(widget.reel.caption!,
                  style: const TextStyle(color: Colors.white, fontSize: 16)),
            ),
        ],
      ),
    );
  }

  Widget _commentSection(BuildContext context) {
    return Row(
      children: [
        const Icon(Icons.comment, color: Colors.white),
        const SizedBox(width: 8),
        Text("Comments coming soon", style: TextStyle(color: Colors.white70)),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    if (!_hasVideo) {
      // Locked/tease state
      return Stack(
        fit: StackFit.expand,
        children: [
          // Optionally display a blurred background or a placeholder
          Container(
            decoration: BoxDecoration(
              color: Colors.black.withOpacity(0.2),
              borderRadius: BorderRadius.circular(16),
            ),
            child: const Center(
              child: Icon(Icons.lock, size: 100, color: Colors.white24),
            ),
          ),
          Positioned.fill(
            child: Container(
              color: Colors.black54,
              child: Center(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    Icon(Icons.lock, size: 48, color: Colors.white),
                    SizedBox(height: 12),
                    Text(
                      "Post today's attempt to unlock the feed.",
                      style: TextStyle(
                        color: Colors.white,
                        fontWeight: FontWeight.bold,
                        fontSize: 20,
                      ),
                      textAlign: TextAlign.center,
                    ),
                    SizedBox(height: 20),
                    Text(
                      '@${widget.reel.user}',
                      style: TextStyle(
                          color: Colors.amber,
                          fontWeight: FontWeight.bold,
                          fontSize: 18),
                    ),
                    if (widget.reel.caption != null &&
                        widget.reel.caption!.isNotEmpty)
                      Padding(
                        padding: const EdgeInsets.only(top: 6.0),
                        child: Text(
                          widget.reel.caption!,
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 16,
                          ),
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ),
        ],
      );
    } else {
      // Normal (unlocked) player
      return Stack(
        fit: StackFit.expand,
        children: [
          _controller.value.isInitialized
              ? Center(
                  child: AspectRatio(
                    aspectRatio: _controller.value.aspectRatio,
                    child: VideoPlayer(_controller),
                  ),
                )
              : const Center(child: CircularProgressIndicator()),
          // Animated rep counter, synced to playback position.
          if (widget.reel.repTimestamps.isNotEmpty &&
              _controller.value.isInitialized)
            _playbackCounter(),
          // Playback speed toggle — fast by default, 1x for judging form.
          Positioned(
            top: 24,
            right: 16,
            child: GestureDetector(
              onTap: _toggleSpeed,
              child: Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                decoration: BoxDecoration(
                  color: Colors.black.withOpacity(0.5),
                  borderRadius: BorderRadius.circular(20),
                  border: Border.all(color: Colors.white38),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(
                      _playbackSpeed == fastSpeed
                          ? Icons.fast_forward
                          : Icons.slow_motion_video,
                      color: Colors.white,
                      size: 18,
                    ),
                    const SizedBox(width: 6),
                    Text(
                      _playbackSpeed == fastSpeed ? '2x' : '1x',
                      style: const TextStyle(
                          color: Colors.white, fontWeight: FontWeight.bold),
                    ),
                  ],
                ),
              ),
            ),
          ),
          Positioned(
            left: 16,
            bottom: 40,
            right: 16,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _captionSection(context),
                const SizedBox(height: 16),
                _commentSection(context),
              ],
            ),
          ),
        ],
      );
    }
  }
}
