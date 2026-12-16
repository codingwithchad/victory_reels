import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:video_player/video_player.dart';

import 'package:victoryreelsapp/models/victory_reel.dart';
import 'package:victoryreelsapp/services/api_service.dart';

/// One attempt in the coach's review queue.
class ReviewItem {
  final VictoryReel reel;

  /// Why it's in the queue: 'mismatch' (counts differ), 'top' (a leader's
  /// best attempt).
  final List<String> reasons;
  final bool needsReview;
  final DateTime? createdAt;

  const ReviewItem({
    required this.reel,
    required this.reasons,
    required this.needsReview,
    this.createdAt,
  });

  factory ReviewItem.fromJson(Map<String, dynamic> json) => ReviewItem(
        reel: VictoryReel.fromJson(json),
        reasons: List<String>.from(json['review_reasons'] ?? const []),
        needsReview: json['needs_review'] == true,
        createdAt: DateTime.tryParse(json['created_at']?.toString() ?? ''),
      );

  static String reasonLabel(String reason) => switch (reason) {
        'mismatch' => 'Counts differ',
        'top' => 'Top score',
        _ => reason,
      };
}

/// The coach's review queue: attempts whose counts disagree, plus the
/// leaders' best attempts. The coach watches each and rules on the count.
class CoachReviewScreen extends StatefulWidget {
  final String challengeId;
  final String challengeTitle;

  /// "reps" or "seconds" (plank), for labels.
  final String unit;

  const CoachReviewScreen({
    super.key,
    required this.challengeId,
    required this.challengeTitle,
    this.unit = 'reps',
  });

  @override
  State<CoachReviewScreen> createState() => _CoachReviewScreenState();
}

class _CoachReviewScreenState extends State<CoachReviewScreen> {
  bool _showAll = false;
  bool _loading = true;
  String? _error;
  List<ReviewItem> _items = [];
  int _flagged = 0;
  int _total = 0;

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
      final data = await ApiService.fetchReviewQueue(widget.challengeId,
          show: _showAll ? 'all' : 'flagged');
      if (!mounted) return;
      setState(() {
        _items = (data['results'] as List)
            .map((r) => ReviewItem.fromJson(r as Map<String, dynamic>))
            .toList();
        _flagged = data['flagged_count'] ?? 0;
        _total = data['total_count'] ?? 0;
        _loading = false;
      });
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = "Couldn't load attempts. Pull down to try again.";
          _loading = false;
        });
      }
    }
  }

  Future<void> _open(ReviewItem item) async {
    final changed = await Navigator.push<bool>(
      context,
      MaterialPageRoute(
        builder: (_) => ReviewAttemptScreen(item: item, unit: widget.unit),
      ),
    );
    if (changed == true) _load();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Review attempts')),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 4),
            child: SegmentedButton<bool>(
              segments: [
                ButtonSegment(
                    value: false, label: Text('Needs review ($_flagged)')),
                ButtonSegment(value: true, label: Text('All ($_total)')),
              ],
              selected: {_showAll},
              onSelectionChanged: (v) {
                setState(() => _showAll = v.first);
                _load();
              },
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
            child: Text(
              "Attempts land here when the athlete's count and the auto "
              'count differ, or when they lead the challenge.',
              style: TextStyle(color: Colors.grey.shade600, fontSize: 13),
            ),
          ),
          Expanded(
            child: RefreshIndicator(
              onRefresh: _load,
              child: _loading
                  ? const Center(child: CircularProgressIndicator())
                  : _error != null
                      ? ListView(children: [
                          Padding(
                            padding: const EdgeInsets.all(32),
                            child: Text(_error!, textAlign: TextAlign.center),
                          )
                        ])
                      : _items.isEmpty
                          ? ListView(children: [
                              Padding(
                                padding: const EdgeInsets.all(32),
                                child: Text(
                                  _showAll
                                      ? 'No attempts posted yet.'
                                      : 'All caught up. Nothing needs a look.',
                                  textAlign: TextAlign.center,
                                  style: const TextStyle(fontSize: 16),
                                ),
                              )
                            ])
                          : ListView.separated(
                              itemCount: _items.length,
                              separatorBuilder: (_, __) =>
                                  const Divider(height: 1),
                              itemBuilder: (_, i) => _ReviewTile(
                                item: _items[i],
                                unit: widget.unit,
                                onTap: () => _open(_items[i]),
                              ),
                            ),
            ),
          ),
        ],
      ),
    );
  }
}

class _ReviewTile extends StatelessWidget {
  final ReviewItem item;
  final String unit;
  final VoidCallback onTap;
  const _ReviewTile(
      {required this.item, required this.unit, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final reel = item.reel;
    final when = item.createdAt == null
        ? ''
        : DateFormat('MMM d, h:mm a').format(item.createdAt!.toLocal());
    return ListTile(
      onTap: onTap,
      leading: Icon(
        reel.isReviewed ? Icons.verified : Icons.pending_actions,
        color: reel.isReviewed ? Colors.blue : Colors.orange,
      ),
      title: Text('@${reel.user}',
          style: const TextStyle(fontWeight: FontWeight.bold)),
      subtitle: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Entered ${reel.claimedReps ?? '—'} · Auto ${reel.detectedReps ?? '—'}'
            '${reel.isReviewed ? ' · Coach ${reel.verifiedReps}' : ''}',
          ),
          if (when.isNotEmpty)
            Text(when, style: TextStyle(color: Colors.grey.shade600)),
          if (item.reasons.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(top: 4),
              child: Wrap(
                spacing: 6,
                children: item.reasons
                    .map((r) => Chip(
                          label: Text(ReviewItem.reasonLabel(r)),
                          visualDensity: VisualDensity.compact,
                          materialTapTargetSize:
                              MaterialTapTargetSize.shrinkWrap,
                          backgroundColor: r == 'mismatch'
                              ? Colors.orange.shade50
                              : Colors.amber.shade50,
                        ))
                    .toList(),
              ),
            ),
        ],
      ),
      isThreeLine: true,
      trailing: const Icon(Icons.chevron_right),
    );
  }
}

/// Watch one attempt and rule on the count that stands.
class ReviewAttemptScreen extends StatefulWidget {
  final ReviewItem item;
  final String unit;
  const ReviewAttemptScreen(
      {super.key, required this.item, this.unit = 'reps'});

  @override
  State<ReviewAttemptScreen> createState() => _ReviewAttemptScreenState();
}

class _ReviewAttemptScreenState extends State<ReviewAttemptScreen> {
  VideoPlayerController? _controller;
  double _speed = 1.0;
  late int _count;
  final TextEditingController _note = TextEditingController();
  bool _saving = false;

  VictoryReel get _reel => widget.item.reel;

  @override
  void initState() {
    super.initState();
    _count = _reel.verifiedReps ?? _reel.claimedReps ?? _reel.detectedReps ?? 0;
    _note.text = _reel.reviewNote ?? '';
    if (_reel.videoUrl.isNotEmpty) {
      _controller = VideoPlayerController.networkUrl(Uri.parse(_reel.videoUrl))
        ..setLooping(true);
      _controller!.initialize().then((_) {
        if (!mounted) return;
        setState(() {});
        _controller!.play();
      });
    }
  }

  @override
  void dispose() {
    _controller?.dispose();
    _note.dispose();
    super.dispose();
  }

  void _toggleSpeed() {
    // Coaches check form at 1x or slower; 0.5x makes depth easy to judge.
    setState(() => _speed = _speed == 1.0 ? 0.5 : 1.0);
    _controller?.setPlaybackSpeed(_speed);
  }

  Future<void> _save() async {
    setState(() => _saving = true);
    try {
      await ApiService.reviewReel(_reel.id,
          verifiedReps: _count, note: _note.text.trim());
      if (mounted) Navigator.pop(context, true);
    } catch (e) {
      if (!mounted) return;
      setState(() => _saving = false);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text("Couldn't save the review. Try again.")),
      );
    }
  }

  Widget _quickPick(String label, int? value) {
    if (value == null) return const SizedBox.shrink();
    final selected = _count == value;
    return ChoiceChip(
      label: Text('$label: $value'),
      selected: selected,
      onSelected: (_) => setState(() => _count = value),
    );
  }

  @override
  Widget build(BuildContext context) {
    final c = _controller;
    return Scaffold(
      appBar: AppBar(title: Text('@${_reel.user}')),
      body: ListView(
        children: [
          AspectRatio(
            aspectRatio: c != null && c.value.isInitialized
                ? c.value.aspectRatio
                : 9 / 16,
            child: Container(
              color: Colors.black,
              child: c == null
                  ? const Center(
                      child: Text('No video',
                          style: TextStyle(color: Colors.white70)))
                  : !c.value.isInitialized
                      ? const Center(child: CircularProgressIndicator())
                      : GestureDetector(
                          onTap: () => setState(
                              () => c.value.isPlaying ? c.pause() : c.play()),
                          child: Stack(
                            children: [
                              VideoPlayer(c),
                              Align(
                                alignment: Alignment.bottomCenter,
                                child: VideoProgressIndicator(c,
                                    allowScrubbing: true),
                              ),
                              Positioned(
                                top: 8,
                                right: 8,
                                child: ActionChip(
                                  label:
                                      Text('${_speed == 1.0 ? '1' : '0.5'}x'),
                                  onPressed: _toggleSpeed,
                                ),
                              ),
                            ],
                          ),
                        ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('How many ${widget.unit} count?',
                    style: const TextStyle(
                        fontSize: 18, fontWeight: FontWeight.bold)),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  children: [
                    _quickPick('Athlete', _reel.claimedReps),
                    if (_reel.detectedReps != _reel.claimedReps)
                      _quickPick('Auto', _reel.detectedReps),
                  ],
                ),
                const SizedBox(height: 12),
                Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    IconButton.filledTonal(
                      key: const ValueKey('review-minus'),
                      onPressed:
                          _count > 0 ? () => setState(() => _count--) : null,
                      icon: const Icon(Icons.remove),
                    ),
                    SizedBox(
                      width: 96,
                      child: Text('$_count',
                          key: const ValueKey('review-count'),
                          textAlign: TextAlign.center,
                          style: const TextStyle(
                              fontSize: 44, fontWeight: FontWeight.bold)),
                    ),
                    IconButton.filledTonal(
                      key: const ValueKey('review-plus'),
                      onPressed: () => setState(() => _count++),
                      icon: const Icon(Icons.add),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _note,
                  maxLength: 255,
                  decoration: const InputDecoration(
                    labelText: 'Note to the athlete (optional)',
                    hintText: 'e.g. two reps were short of depth',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 8),
                ElevatedButton.icon(
                  onPressed: _saving ? null : _save,
                  style: ElevatedButton.styleFrom(
                    minimumSize: const Size.fromHeight(48),
                    backgroundColor: Colors.blue,
                    foregroundColor: Colors.white,
                  ),
                  icon: const Icon(Icons.verified),
                  label: Text(_reel.isReviewed
                      ? 'Update ruling: $_count'
                      : 'Confirm $_count ${widget.unit}'),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
