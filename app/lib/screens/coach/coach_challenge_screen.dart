import 'package:flutter/material.dart';

import 'package:victoryreelsapp/models/coach.dart';
import 'package:victoryreelsapp/screens/challenges/challenge_details_screen.dart';
import 'package:victoryreelsapp/services/api_service.dart';
import 'package:victoryreelsapp/services/depth_standard.dart';
import 'package:victoryreelsapp/widgets/challenge/demo_video.dart';
import 'coach_review_screen.dart';

/// Running one challenge: who coaches it, its depth standard, its demo, and
/// its attempts to review. Open to its coaches and the gym's admins.
class CoachChallengeScreen extends StatefulWidget {
  final String challengeId;
  final CoachAccess access;
  const CoachChallengeScreen(
      {super.key, required this.challengeId, required this.access});

  @override
  State<CoachChallengeScreen> createState() => _CoachChallengeScreenState();
}

class _CoachChallengeScreenState extends State<CoachChallengeScreen> {
  Map<String, dynamic>? _c;
  String? _error;
  bool _busy = false;

  String get _movement => _c?['challenge_type']?.toString() ?? '';
  List<ChallengeDemo> get _demos => ChallengeDemo.listFrom(_c?['demos']);
  ChallengeDemo? get _demo => ChallengeDemo.find(_demos, _movement);
  List<Map<String, dynamic>> get _coaches =>
      List<Map<String, dynamic>>.from(_c?['coaches'] ?? const []);

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final c = await ApiService.fetchCoachChallenge(widget.challengeId);
      if (mounted) setState(() => _c = c);
    } catch (_) {
      if (mounted) setState(() => _error = "Couldn't load this challenge.");
    }
  }

  Future<void> _run(Future<void> Function() action, String failure) async {
    setState(() => _busy = true);
    try {
      await action();
      await _load();
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(failure)));
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _editCoaches() async {
    final staff = (await ApiService.fetchGymStaff(_c!['gym'].toString()))
        .map((m) => StaffMember.fromJson(m as Map<String, dynamic>))
        .where((m) => m.isStaff)
        .toList();
    if (!mounted) return;
    final chosen = await showDialog<Set<int>>(
      context: context,
      builder: (_) => _CoachPicker(
        staff: staff,
        selected: _coaches.map((c) => c['id'] as int).toSet(),
      ),
    );
    if (chosen == null || chosen.isEmpty) return;
    await _run(
      () => ApiService.updateCoachChallenge(
          widget.challengeId, {'coach_ids': chosen.toList()}),
      "Couldn't change the coaches.",
    );
  }

  Future<void> _editDepth(DepthStandard std) async {
    final angle = await showDialog<int>(
      context: context,
      builder: (_) => _DepthDialog(
          std: std, angle: std.effectiveAngle(_c!['depth_angle'] as int?)),
    );
    if (angle == null) return;
    await _run(
      () => ApiService.updateCoachChallenge(widget.challengeId,
          {'depth_angle': angle == std.defaultAngle ? null : angle}),
      "Couldn't change the depth standard.",
    );
  }

  Future<void> _editDemo() async {
    final choice = await pickDemo(
      context,
      movement: _movement,
      canRemove: _demo != null,
      removeRequested: () => _run(
          () => ApiService.deleteDemo(widget.challengeId, _movement),
          "Couldn't remove the demo."),
    );
    if (choice == null) return;
    await _run(() => choice.save(widget.challengeId, _movement),
        "Couldn't save the demo. Try again.");
  }

  void _openReviews() {
    final theme = Theme.of(context);
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => Theme(
          data: theme,
          child: Scaffold(
            appBar: AppBar(title: Text('Review · ${_c!['title']}')),
            body: CoachReviewList(challengeId: widget.challengeId),
          ),
        ),
      ),
    ).then((_) => _load());
  }

  void _openAthleteView() {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => ChallengeDetailsScreen(
          challengeId: widget.challengeId,
          challengeTitle: _c!['title']?.toString() ?? '',
        ),
      ),
    );
  }

  Widget _section(String title, String value,
      {VoidCallback? onEdit, Key? key}) {
    return ListTile(
      key: key,
      contentPadding: EdgeInsets.zero,
      title: Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
      subtitle: Text(value),
      trailing: onEdit == null
          ? null
          : TextButton(
              onPressed: _busy ? null : onEdit, child: const Text('Change')),
    );
  }

  @override
  Widget build(BuildContext context) {
    final c = _c;
    return Scaffold(
      appBar: AppBar(title: Text(c?['title']?.toString() ?? 'Challenge')),
      body: _error != null
          ? Center(child: Text(_error!))
          : c == null
              ? const Center(child: CircularProgressIndicator())
              : ListView(
                  padding: const EdgeInsets.all(16),
                  children: [
                    Text(
                      '${c['challenge_type']} · ${c['gym_name'] ?? ''}\n'
                      '${c['start_date']} to ${c['end_date']} · '
                      '${c['participants_count'] ?? 0} athletes',
                      style: TextStyle(color: Colors.grey.shade700),
                    ),
                    const SizedBox(height: 16),
                    FilledButton.icon(
                      key: const ValueKey('coach-open-reviews'),
                      style: FilledButton.styleFrom(
                          minimumSize: const Size.fromHeight(48)),
                      icon: const Icon(Icons.fact_check_outlined),
                      label: Text(
                          'Review attempts (${c['flagged_count'] ?? 0} waiting)'),
                      onPressed: _openReviews,
                    ),
                    const SizedBox(height: 8),
                    const Divider(),
                    _section(
                      'Coaches running it',
                      _coaches.isEmpty
                          ? 'No one yet'
                          : _coaches.map((x) => '@${x['username']}').join(', '),
                      onEdit: _editCoaches,
                      key: const ValueKey('coach-edit-coaches'),
                    ),
                    if (DepthStandard.forMovement(_movement) case final std?)
                      _section(
                        'Depth standard',
                        std.describe(
                            std.effectiveAngle(c['depth_angle'] as int?)),
                        onEdit: () => _editDepth(std),
                      ),
                    _section(
                      'Demo video',
                      _demo == null
                          ? 'None yet. Athletes see it before they record.'
                          : _demo!.isLink
                              ? _demo!.link!
                              : 'Video',
                      onEdit: _editDemo,
                    ),
                    if (_demo != null) WatchDemoButton(demo: _demo),
                    const Divider(),
                    OutlinedButton.icon(
                      icon: const Icon(Icons.person_outline),
                      label: const Text('Open as an athlete (join, record)'),
                      onPressed: _openAthleteView,
                    ),
                  ],
                ),
    );
  }
}

class _CoachPicker extends StatefulWidget {
  final List<StaffMember> staff;
  final Set<int> selected;
  const _CoachPicker({required this.staff, required this.selected});

  @override
  State<_CoachPicker> createState() => _CoachPickerState();
}

class _CoachPickerState extends State<_CoachPicker> {
  late final Set<int> _selected = {...widget.selected};

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Who runs this challenge?'),
      content: SizedBox(
        width: double.maxFinite,
        child: ListView(
          shrinkWrap: true,
          children: widget.staff
              .map((m) => CheckboxListTile(
                    value: _selected.contains(m.id),
                    title: Text('@${m.username}'),
                    subtitle: Text(StaffMember.roleLabel(m.role)),
                    onChanged: (on) => setState(() => on == true
                        ? _selected.add(m.id)
                        : _selected.remove(m.id)),
                  ))
              .toList(),
        ),
      ),
      actions: [
        TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel')),
        TextButton(
          onPressed: _selected.isEmpty
              ? null
              : () => Navigator.pop(context, _selected),
          child: const Text('Save'),
        ),
      ],
    );
  }
}

class _DepthDialog extends StatefulWidget {
  final DepthStandard std;
  final int angle;
  const _DepthDialog({required this.std, required this.angle});

  @override
  State<_DepthDialog> createState() => _DepthDialogState();
}

class _DepthDialogState extends State<_DepthDialog> {
  late int _angle = widget.angle;

  @override
  Widget build(BuildContext context) {
    final std = widget.std;
    return AlertDialog(
      title: const Text('Depth standard'),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('A rep counts when the ${std.joint} bends below this angle. '
              'Lower is deeper. Applies to attempts recorded from now on.'),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            children: std.presets
                .map((p) => ChoiceChip(
                      label: Text('${p.label} ${p.angle}°'),
                      selected: _angle == p.angle,
                      onSelected: (_) => setState(() => _angle = p.angle),
                    ))
                .toList(),
          ),
          Slider(
            value: _angle.toDouble(),
            min: std.minAngle.toDouble(),
            max: std.maxAngle.toDouble(),
            divisions: std.maxAngle - std.minAngle,
            label: '$_angle°',
            onChanged: (v) => setState(() => _angle = v.round()),
          ),
          Text(std.describe(_angle)),
        ],
      ),
      actions: [
        TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel')),
        TextButton(
            onPressed: () => Navigator.pop(context, _angle),
            child: const Text('Save')),
      ],
    );
  }
}
