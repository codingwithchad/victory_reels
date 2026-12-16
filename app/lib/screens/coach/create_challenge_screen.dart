import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';
import 'package:victoryreelsapp/models/coach.dart';
import 'package:victoryreelsapp/services/api_service.dart';
import 'package:victoryreelsapp/services/depth_standard.dart';
import 'package:victoryreelsapp/services/exercise_tracker.dart';
import 'package:victoryreelsapp/widgets/challenge/demo_video.dart';
import 'package:victoryreelsapp/widgets/victory_reel_recording/depth_gauge.dart';

/// Creating a challenge: in the coach section, for a gym's coaches and
/// admins only (the server checks too). Pops with true once created.
class CreateChallengeScreen extends StatefulWidget {
  /// Most athletes in one challenge. Mirrors Challenge.MAX_PARTICIPANTS_LIMIT
  /// on the server.
  static const int maxParticipants = 12;

  final CoachAccess access;
  const CreateChallengeScreen({super.key, required this.access});

  @override
  State<CreateChallengeScreen> createState() => _CreateChallengeScreenState();
}

class _CreateChallengeScreenState extends State<CreateChallengeScreen> {
  final PageController _pageController = PageController();
  int _currentStep = 0;
  static const int _totalSteps = 6;
  static const int _repsStep = 2;
  static const int _inviteStep = 5;

  // Step 1 — exercise type
  String _challengeType = 'Pushups';

  // Step 2 — the standard: how deep a rep must go (pushups/squats; null =
  // the default) and the coach's demo of the movement (optional).
  int? _depthAngle;
  DemoChoice? _demo;

  // Step 2 — daily rep goal
  int _dailyReps = 20;
  final TextEditingController _repsController =
      TextEditingController(text: '20');

  // Step 3 — duration
  int _durationDays = 30;

  // Step 3 — recording window for a single attempt (seconds)
  int _attemptSeconds = 20;

  // Step 4 — challenge name
  late TextEditingController _titleController;
  bool _titleEdited = false;

  // Step 6 — gym, who runs it, invites, start date. (Friends UI hidden —
  // the gym is the social boundary.)
  late CoachGym _gym = widget.access.staffGyms.first;
  // The gym's coaches and admins, to choose who runs the challenge.
  List<StaffMember> _staff = [];
  // Who runs it. Starts as you; an admin may hand it to other coaches.
  late final Set<int> _coachIds = {
    if (widget.access.userId != null) widget.access.userId!,
  };
  List<Map<String, dynamic>> _gymMates = [];
  final Set<String> _selectedMateIds = {};
  bool _loadingGymMates = false;
  DateTime _startDate = DateTime.now();
  bool _isCreating = false;
  // Private by default. When on, each athlete may opt in to share their
  // reel with the whole gym (they still choose per attempt).
  bool _openToGym = false;
  // Taking part as an athlete is separate from coaching and optional: a gym
  // coach running it for members usually doesn't; a friend running the
  // group usually does.
  bool _joinAsParticipant = false;

  @override
  void initState() {
    super.initState();
    _titleController = TextEditingController(text: _suggestedTitle());
  }

  @override
  void dispose() {
    _pageController.dispose();
    _repsController.dispose();
    _titleController.dispose();
    super.dispose();
  }

  String _suggestedTitle() => 'My $_durationDays-Day $_challengeType Challenge';

  void _refreshSuggestedTitle() {
    if (!_titleEdited) {
      _titleController.text = _suggestedTitle();
    }
  }

  void _nextStep() {
    if (_currentStep == _repsStep) {
      // Commit reps text field value before moving on
      final parsed = int.tryParse(_repsController.text);
      if (parsed == null || parsed <= 0) {
        _showError('Enter a valid rep count.');
        return;
      }
      setState(() => _dailyReps = parsed);
    }

    if (_currentStep < _totalSteps - 1) {
      setState(() => _currentStep++);
      _pageController.animateToPage(
        _currentStep,
        duration: const Duration(milliseconds: 300),
        curve: Curves.easeInOut,
      );
      // Load gym-mates when arriving at the invite step
      if (_currentStep == _inviteStep &&
          _gymMates.isEmpty &&
          !_loadingGymMates) {
        _loadGymMates();
      }
    }
  }

  void _prevStep() {
    if (_currentStep > 0) {
      setState(() => _currentStep--);
      _pageController.animateToPage(
        _currentStep,
        duration: const Duration(milliseconds: 300),
        curve: Curves.easeInOut,
      );
    }
  }

  /// The chosen gym's members (to invite) and staff (to run it).
  Future<void> _loadGymMates() async {
    setState(() => _loadingGymMates = true);
    try {
      final mates = await ApiService.fetchGymMembers(_gym.id);
      final staff = await ApiService.fetchGymStaff(_gym.id);
      if (!mounted) return;
      setState(() {
        _gymMates = List<Map<String, dynamic>>.from(mates);
        _staff = staff
            .map((m) => StaffMember.fromJson(m as Map<String, dynamic>))
            .where((m) => m.isStaff)
            .toList();
        _loadingGymMates = false;
      });
    } catch (_) {
      if (mounted) setState(() => _loadingGymMates = false);
    }
  }

  void _changeGym(CoachGym gym) {
    setState(() {
      _gym = gym;
      _selectedMateIds.clear();
      _coachIds
        ..clear()
        ..addAll([if (widget.access.userId != null) widget.access.userId!]);
      _gymMates = [];
      _staff = [];
    });
    _loadGymMates();
  }

  Future<void> _createChallenge() async {
    setState(() => _isCreating = true);
    try {
      final start = _startDate;
      final end = start.add(Duration(days: _durationDays));
      final hasDepth = DepthStandard.forMovement(_challengeType) != null;

      final data = {
        'title': _titleController.text.trim(),
        'challenge_type': _challengeType,
        'daily_reps_required': _dailyReps,
        'duration': _durationDays,
        'attempt_seconds': _attemptSeconds,
        'start_date': DateFormat('yyyy-MM-dd').format(start),
        'end_date': DateFormat('yyyy-MM-dd').format(end),
        // Every spot open: invited athletes and gym members who find it
        // can join until it's full.
        'max_participants': CreateChallengeScreen.maxParticipants,
        'join_as_participant': _joinAsParticipant,
        if (hasDepth && _depthAngle != null) 'depth_angle': _depthAngle,
        // Only this gym's members can find and join it.
        'gym': _gym.id,
        'open_to_gym': _openToGym,
        if (_coachIds.isNotEmpty) 'coach_ids': _coachIds.toList(),
      };

      final result = await ApiService.createChallenge(data);
      final challengeId = result['id'].toString();

      // The demo needs the challenge to exist first. If it fails the
      // challenge still stands; the coach can add it from the challenge page.
      if (_demo != null) {
        try {
          await _demo!.save(challengeId, _challengeType);
        } catch (_) {
          _showError("Challenge created, but the demo didn't upload. "
              'Add it from the challenge page.');
        }
      }

      // Send invites to each selected gym-mate (fire-and-forget, don't block)
      for (final mateId in _selectedMateIds) {
        ApiService.inviteToChallenge(challengeId, mateId)
            .catchError((_) => <String, dynamic>{});
      }

      if (!mounted) return;
      _showError('"${result['title']}" is live.');
      Navigator.pop(context, true);
    } catch (e) {
      setState(() => _isCreating = false);
      _showError('Failed to create challenge. Please try again.');
    }
  }

  void _showError(String message) {
    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(message)));
  }

  Future<void> _pickDate() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: _startDate,
      firstDate: DateTime.now(),
      lastDate: DateTime.now().add(const Duration(days: 365)),
    );
    if (picked != null) setState(() => _startDate = picked);
  }

  // ── Build ────────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0A0A0A),
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        leading: _currentStep > 0
            ? IconButton(
                icon: const Icon(Icons.arrow_back_ios, color: Colors.white),
                onPressed: _prevStep,
              )
            : const CloseButton(color: Colors.white),
        title: _StepIndicator(current: _currentStep, total: _totalSteps),
        centerTitle: true,
      ),
      body: PageView(
        controller: _pageController,
        physics: const NeverScrollableScrollPhysics(),
        children: [
          _StepExercise(
            selected: _challengeType,
            onSelect: (type) => setState(() {
              if (type != _challengeType) {
                // Depth angles and demos belong to one movement.
                _depthAngle = null;
                _demo = null;
              }
              _challengeType = type;
              _refreshSuggestedTitle();
            }),
          ),
          _StepStandard(
            movement: _challengeType,
            depthAngle: _depthAngle,
            onDepthAngle: (a) => setState(() => _depthAngle = a),
            demo: _demo,
            onPickDemo: () async {
              final choice = await pickDemo(
                context,
                movement: _challengeType,
                canRemove: _demo != null,
                removeRequested: () => setState(() => _demo = null),
              );
              if (choice != null) setState(() => _demo = choice);
            },
          ),
          _StepReps(
            controller: _repsController,
            onPreset: (v) {
              setState(() => _dailyReps = v);
              _repsController.text = v.toString();
            },
          ),
          _StepDuration(
            selected: _durationDays,
            onSelect: (d) => setState(() {
              _durationDays = d;
              _refreshSuggestedTitle();
            }),
            attemptSeconds: _attemptSeconds,
            onSelectAttemptSeconds: (s) => setState(() => _attemptSeconds = s),
          ),
          _StepName(
            controller: _titleController,
            onChanged: (_) => setState(() => _titleEdited = true),
          ),
          _StepInvite(
            gymMates: _gymMates,
            loading: _loadingGymMates,
            selected: _selectedMateIds,
            startDate: _startDate,
            onToggleMate: (id) => setState(() {
              final spots = CreateChallengeScreen.maxParticipants -
                  (_joinAsParticipant ? 1 : 0);
              if (_selectedMateIds.contains(id)) {
                _selectedMateIds.remove(id);
              } else if (_selectedMateIds.length < spots) {
                _selectedMateIds.add(id);
              } else {
                _showError(
                    'A challenge holds ${CreateChallengeScreen.maxParticipants} athletes.');
              }
            }),
            onStartToday: () => setState(() => _startDate = DateTime.now()),
            onPickDate: _pickDate,
            gyms: widget.access.staffGyms,
            gym: _gym,
            onGymChanged: _changeGym,
            staff: _staff,
            coachIds: _coachIds,
            myId: widget.access.userId,
            onToggleCoach: (id) => setState(() {
              // Someone has to run it.
              if (_coachIds.contains(id)) {
                if (_coachIds.length > 1) _coachIds.remove(id);
              } else {
                _coachIds.add(id);
              }
            }),
            openToGym: _openToGym,
            onOpenToGymChanged: (v) => setState(() => _openToGym = v),
            joinAsParticipant: _joinAsParticipant,
            onJoinAsParticipantChanged: (v) =>
                setState(() => _joinAsParticipant = v),
          ),
        ],
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(24, 8, 24, 16),
          child: _currentStep < _totalSteps - 1
              ? ElevatedButton(
                  onPressed: _nextStep,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.blue,
                    minimumSize: const Size.fromHeight(52),
                    shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(14)),
                  ),
                  child: const Text('Continue',
                      style:
                          TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
                )
              : ElevatedButton(
                  onPressed: _isCreating ? null : _createChallenge,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.blue,
                    minimumSize: const Size.fromHeight(52),
                    shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(14)),
                  ),
                  child: _isCreating
                      ? const SizedBox(
                          height: 22,
                          width: 22,
                          child: CircularProgressIndicator(
                              strokeWidth: 2, color: Colors.white))
                      : const Text('Launch Challenge 🚀',
                          style: TextStyle(
                              fontSize: 16, fontWeight: FontWeight.bold)),
                ),
        ),
      ),
    );
  }
}

// ── Step indicator ──────────────────────────────────────────────────────────

class _StepIndicator extends StatelessWidget {
  final int current;
  final int total;
  const _StepIndicator({required this.current, required this.total});

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: List.generate(total, (i) {
        final active = i == current;
        return AnimatedContainer(
          duration: const Duration(milliseconds: 250),
          margin: const EdgeInsets.symmetric(horizontal: 3),
          width: active ? 20 : 6,
          height: 6,
          decoration: BoxDecoration(
            color: active ? Colors.blue : Colors.white24,
            borderRadius: BorderRadius.circular(3),
          ),
        );
      }),
    );
  }
}

// ── Step 1: Exercise ────────────────────────────────────────────────────────

class _StepExercise extends StatelessWidget {
  final String selected;
  final ValueChanged<String> onSelect;
  const _StepExercise({required this.selected, required this.onSelect});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const SizedBox(height: 32),
          const Text('What\'s the challenge?',
              style: TextStyle(
                  fontSize: 28,
                  fontWeight: FontWeight.bold,
                  color: Colors.white)),
          const SizedBox(height: 8),
          const Text('Pick one exercise for this challenge.',
              style: TextStyle(fontSize: 16, color: Colors.white54)),
          const SizedBox(height: 40),
          Row(
            children: [
              Expanded(
                  child: _ExerciseCard(
                emoji: '💪',
                label: 'Pushups',
                selected: selected == 'Pushups',
                onTap: () => onSelect('Pushups'),
              )),
              const SizedBox(width: 16),
              Expanded(
                  child: _ExerciseCard(
                emoji: '🦵',
                label: 'Squats',
                selected: selected == 'Squats',
                onTap: () => onSelect('Squats'),
              )),
              const SizedBox(width: 16),
              Expanded(
                  child: _ExerciseCard(
                emoji: '⏱️',
                label: 'Plank',
                selected: selected == 'Plank',
                onTap: () => onSelect('Plank'),
              )),
            ],
          ),
        ],
      ),
    );
  }
}

class _ExerciseCard extends StatelessWidget {
  final String emoji;
  final String label;
  final bool selected;
  final VoidCallback onTap;
  const _ExerciseCard(
      {required this.emoji,
      required this.label,
      required this.selected,
      required this.onTap});

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 200),
        height: 160,
        decoration: BoxDecoration(
          color: selected ? Colors.blue : const Color(0xFF1C1C1E),
          borderRadius: BorderRadius.circular(20),
          border: Border.all(
            color: selected ? Colors.blue : Colors.white12,
            width: 2,
          ),
        ),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(emoji, style: const TextStyle(fontSize: 48)),
            const SizedBox(height: 12),
            Text(label,
                style: const TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                    color: Colors.white)),
          ],
        ),
      ),
    );
  }
}

// ── Step 2: The standard (depth + demo) ─────────────────────────────────────

class _StepStandard extends StatelessWidget {
  final String movement;
  final int? depthAngle;
  final ValueChanged<int?> onDepthAngle;
  final DemoChoice? demo;
  final VoidCallback onPickDemo;

  const _StepStandard({
    required this.movement,
    required this.depthAngle,
    required this.onDepthAngle,
    required this.demo,
    required this.onPickDemo,
  });

  @override
  Widget build(BuildContext context) {
    final std = DepthStandard.forMovement(movement);
    return ListView(
      padding: const EdgeInsets.symmetric(horizontal: 24),
      children: [
        const SizedBox(height: 32),
        const Text('Set the standard',
            style: TextStyle(
                fontSize: 28,
                fontWeight: FontWeight.bold,
                color: Colors.white)),
        const SizedBox(height: 8),
        Text(
            std == null
                ? 'Show athletes the form you expect.'
                : 'How deep must a rep go to count? Show athletes the form '
                    'you expect.',
            style: const TextStyle(fontSize: 16, color: Colors.white54)),
        if (std != null) ...[
          const SizedBox(height: 28),
          _DepthPicker(
              std: std,
              angle: std.effectiveAngle(depthAngle),
              onChanged: onDepthAngle),
        ],
        const SizedBox(height: 28),
        const Text('Demo video (optional)',
            style: TextStyle(
                fontSize: 15,
                fontWeight: FontWeight.w600,
                color: Colors.white70)),
        const SizedBox(height: 6),
        const Text(
            'Record yourself, upload a video, or link one (e.g. YouTube). '
            'Athletes can watch it every day before they record.',
            style: TextStyle(fontSize: 13, color: Colors.white38)),
        const SizedBox(height: 12),
        OutlinedButton.icon(
          key: const ValueKey('pick-demo'),
          onPressed: onPickDemo,
          style: OutlinedButton.styleFrom(
            foregroundColor: Colors.white,
            side: const BorderSide(color: Colors.white24),
            minimumSize: const Size.fromHeight(52),
            shape:
                RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
          ),
          icon: Icon(demo == null ? Icons.add : Icons.check_circle,
              color: demo == null ? Colors.white : Colors.greenAccent),
          label: Text(
            demo == null ? 'Add a $movement demo' : demo!.summary,
            overflow: TextOverflow.ellipsis,
          ),
        ),
        const SizedBox(height: 24),
      ],
    );
  }
}

/// Named presets plus a slider, with a static gauge showing the standard
/// the way athletes will see it while recording.
class _DepthPicker extends StatelessWidget {
  final DepthStandard std;
  final int angle;
  final ValueChanged<int?> onChanged;

  const _DepthPicker(
      {required this.std, required this.angle, required this.onChanged});

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Depth standard',
                  style: const TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w600,
                      color: Colors.white70)),
              const SizedBox(height: 4),
              Text(
                  'The rep counts when the ${std.joint} bends below this '
                  'angle. Lower is deeper.',
                  style: const TextStyle(fontSize: 13, color: Colors.white38)),
              const SizedBox(height: 12),
              ...std.presets.map((p) {
                final selected = p.angle == angle;
                return Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: GestureDetector(
                    onTap: () =>
                        onChanged(p.angle == std.defaultAngle ? null : p.angle),
                    child: AnimatedContainer(
                      duration: const Duration(milliseconds: 200),
                      padding: const EdgeInsets.symmetric(
                          horizontal: 14, vertical: 10),
                      decoration: BoxDecoration(
                        color: selected ? Colors.blue : const Color(0xFF1C1C1E),
                        borderRadius: BorderRadius.circular(12),
                        border: Border.all(
                            color: selected ? Colors.blue : Colors.white12),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('${p.label} · ${p.angle}°',
                              style: const TextStyle(
                                  color: Colors.white,
                                  fontWeight: FontWeight.bold)),
                          Text(p.hint,
                              style: const TextStyle(
                                  color: Colors.white60, fontSize: 12)),
                        ],
                      ),
                    ),
                  ),
                );
              }),
              Text('Custom: $angle°',
                  style: const TextStyle(color: Colors.white54)),
              Slider(
                key: const ValueKey('depth-slider'),
                value: angle.toDouble(),
                min: std.minAngle.toDouble(),
                max: std.maxAngle.toDouble(),
                divisions: std.maxAngle - std.minAngle,
                label: '$angle°',
                onChanged: (v) {
                  final a = v.round();
                  onChanged(a == std.defaultAngle ? null : a);
                },
              ),
            ],
          ),
        ),
        const SizedBox(width: 16),
        SizedBox(
          height: 260,
          child: DepthGauge(
            reading: GaugeReading(
              angle: null,
              downThreshold: angle.toDouble(),
              upThreshold: std.lockoutAngle.toDouble(),
              isDown: false,
            ),
          ),
        ),
      ],
    );
  }
}

// ── Step 3: Daily Reps ──────────────────────────────────────────────────────

class _StepReps extends StatelessWidget {
  final TextEditingController controller;
  final ValueChanged<int> onPreset;
  const _StepReps({required this.controller, required this.onPreset});

  @override
  Widget build(BuildContext context) {
    const presets = [10, 20, 30, 50, 100];
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const SizedBox(height: 32),
          const Text('Daily rep goal?',
              style: TextStyle(
                  fontSize: 28,
                  fontWeight: FontWeight.bold,
                  color: Colors.white)),
          const SizedBox(height: 8),
          const Text('How many reps should everyone hit each day?',
              style: TextStyle(fontSize: 16, color: Colors.white54)),
          const SizedBox(height: 40),
          // Large number input
          Center(
            child: SizedBox(
              width: 140,
              child: TextField(
                controller: controller,
                keyboardType: TextInputType.number,
                inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                textAlign: TextAlign.center,
                style: const TextStyle(
                    fontSize: 56,
                    fontWeight: FontWeight.bold,
                    color: Colors.white),
                decoration: const InputDecoration(
                  border: InputBorder.none,
                  hintText: '20',
                  hintStyle: TextStyle(color: Colors.white24, fontSize: 56),
                ),
              ),
            ),
          ),
          const Center(
            child: Text('reps / day',
                style: TextStyle(fontSize: 16, color: Colors.white38)),
          ),
          const SizedBox(height: 32),
          // Quick presets
          Wrap(
            spacing: 10,
            children: presets.map((v) {
              return ActionChip(
                label: Text('$v'),
                backgroundColor: const Color(0xFF1C1C1E),
                labelStyle: const TextStyle(color: Colors.white),
                side: const BorderSide(color: Colors.white24),
                onPressed: () => onPreset(v),
              );
            }).toList(),
          ),
        ],
      ),
    );
  }
}

// ── Step 3: Duration ────────────────────────────────────────────────────────

class _StepDuration extends StatelessWidget {
  final int selected;
  final ValueChanged<int> onSelect;
  final int attemptSeconds;
  final ValueChanged<int> onSelectAttemptSeconds;
  const _StepDuration({
    required this.selected,
    required this.onSelect,
    required this.attemptSeconds,
    required this.onSelectAttemptSeconds,
  });

  @override
  Widget build(BuildContext context) {
    const options = [
      {'days': 7, 'label': '7 days', 'sub': 'Quick sprint'},
      {'days': 14, 'label': '14 days', 'sub': 'Two weeks'},
      {'days': 30, 'label': '30 days', 'sub': 'Build a habit'},
    ];
    const attemptOptions = [20, 30, 45, 60, 90, 120];

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const SizedBox(height: 32),
          const Text('How long?',
              style: TextStyle(
                  fontSize: 28,
                  fontWeight: FontWeight.bold,
                  color: Colors.white)),
          const SizedBox(height: 8),
          const Text('Pick the challenge length.',
              style: TextStyle(fontSize: 16, color: Colors.white54)),
          const SizedBox(height: 40),
          ...options.map((o) {
            final days = o['days'] as int;
            final isSelected = selected == days;
            return GestureDetector(
              onTap: () => onSelect(days),
              child: AnimatedContainer(
                duration: const Duration(milliseconds: 200),
                margin: const EdgeInsets.only(bottom: 14),
                padding:
                    const EdgeInsets.symmetric(horizontal: 20, vertical: 18),
                decoration: BoxDecoration(
                  color: isSelected ? Colors.blue : const Color(0xFF1C1C1E),
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(
                    color: isSelected ? Colors.blue : Colors.white12,
                  ),
                ),
                child: Row(
                  children: [
                    Text(o['label'] as String,
                        style: const TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.bold,
                            color: Colors.white)),
                    const Spacer(),
                    Text(o['sub'] as String,
                        style: const TextStyle(
                            fontSize: 14, color: Colors.white54)),
                    const SizedBox(width: 8),
                    Icon(
                      isSelected ? Icons.check_circle : Icons.circle_outlined,
                      color: isSelected ? Colors.white : Colors.white24,
                    ),
                  ],
                ),
              ),
            );
          }),
          const SizedBox(height: 24),
          const Text('Attempt recording length',
              style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w600,
                  color: Colors.white70)),
          const SizedBox(height: 6),
          const Text('How long each Victory Reel attempt can be recorded.',
              style: TextStyle(fontSize: 13, color: Colors.white38)),
          const SizedBox(height: 12),
          Wrap(
            spacing: 10,
            runSpacing: 10,
            children: attemptOptions.map((s) {
              final isSelected = attemptSeconds == s;
              return ChoiceChip(
                label: Text('${s}s'),
                selected: isSelected,
                onSelected: (_) => onSelectAttemptSeconds(s),
                selectedColor: Colors.blue,
                backgroundColor: const Color(0xFF1C1C1E),
                labelStyle: TextStyle(
                  color: isSelected ? Colors.white : Colors.white70,
                  fontWeight: isSelected ? FontWeight.bold : FontWeight.normal,
                ),
                side: BorderSide(
                    color: isSelected ? Colors.blue : Colors.white24),
              );
            }).toList(),
          ),
        ],
      ),
    );
  }
}

// ── Step 4: Name ────────────────────────────────────────────────────────────

class _StepName extends StatelessWidget {
  final TextEditingController controller;
  final ValueChanged<String> onChanged;
  const _StepName({required this.controller, required this.onChanged});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const SizedBox(height: 32),
          const Text('Name your challenge',
              style: TextStyle(
                  fontSize: 28,
                  fontWeight: FontWeight.bold,
                  color: Colors.white)),
          const SizedBox(height: 8),
          const Text('Give it a name your gym-mates will remember.',
              style: TextStyle(fontSize: 16, color: Colors.white54)),
          const SizedBox(height: 40),
          TextField(
            controller: controller,
            onChanged: onChanged,
            maxLength: 60,
            style: const TextStyle(fontSize: 22, color: Colors.white),
            decoration: InputDecoration(
              counterStyle: const TextStyle(color: Colors.white38),
              filled: true,
              fillColor: const Color(0xFF1C1C1E),
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(14),
                borderSide: BorderSide.none,
              ),
              hintText: 'Challenge name...',
              hintStyle: const TextStyle(color: Colors.white24),
            ),
          ),
        ],
      ),
    );
  }
}

// ── Step 5: Invite + Start ──────────────────────────────────────────────────

class _StepInvite extends StatelessWidget {
  final List<Map<String, dynamic>> gymMates;
  final bool loading;
  final Set<String> selected;
  final DateTime startDate;
  final ValueChanged<String> onToggleMate;
  final VoidCallback onStartToday;
  final VoidCallback onPickDate;
  final List<CoachGym> gyms;
  final CoachGym gym;
  final ValueChanged<CoachGym> onGymChanged;
  final List<StaffMember> staff;
  final Set<int> coachIds;
  final int? myId;
  final ValueChanged<int> onToggleCoach;
  final bool openToGym;
  final ValueChanged<bool> onOpenToGymChanged;
  final bool joinAsParticipant;
  final ValueChanged<bool> onJoinAsParticipantChanged;

  const _StepInvite({
    required this.gymMates,
    required this.loading,
    required this.selected,
    required this.startDate,
    required this.onToggleMate,
    required this.onStartToday,
    required this.onPickDate,
    required this.gyms,
    required this.gym,
    required this.onGymChanged,
    required this.staff,
    required this.coachIds,
    required this.myId,
    required this.onToggleCoach,
    required this.openToGym,
    required this.onOpenToGymChanged,
    required this.joinAsParticipant,
    required this.onJoinAsParticipantChanged,
  });

  bool get _isToday {
    final now = DateTime.now();
    return startDate.year == now.year &&
        startDate.month == now.month &&
        startDate.day == now.day;
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const SizedBox(height: 32),
          const Text('Invite & launch',
              style: TextStyle(
                  fontSize: 28,
                  fontWeight: FontWeight.bold,
                  color: Colors.white)),
          const SizedBox(height: 8),
          const Text(
              'Pick who runs it and who to invite, then set a start date.',
              style: TextStyle(fontSize: 16, color: Colors.white54)),
          const SizedBox(height: 16),

          if (gyms.length > 1)
            DropdownButton<String>(
              value: gym.id,
              isExpanded: true,
              dropdownColor: const Color(0xFF1C1C1E),
              style: const TextStyle(color: Colors.white, fontSize: 16),
              items: gyms
                  .map(
                      (g) => DropdownMenuItem(value: g.id, child: Text(g.name)))
                  .toList(),
              onChanged: (id) =>
                  onGymChanged(gyms.firstWhere((g) => g.id == id)),
            ),

          // Who runs it: any of the gym's coaches and admins.
          const Text('Coaches running it',
              style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w600,
                  color: Colors.white70)),
          const SizedBox(height: 6),
          Wrap(
            spacing: 8,
            runSpacing: 4,
            children: (staff.isEmpty && myId != null
                    ? [StaffMember(id: myId!, username: 'You', role: 'coach')]
                    : staff)
                .map((m) => FilterChip(
                      key: ValueKey('coach-chip-${m.id}'),
                      label: Text(m.id == myId ? 'You' : '@${m.username}'),
                      selected: coachIds.contains(m.id),
                      onSelected: (_) => onToggleCoach(m.id),
                      selectedColor: Colors.teal,
                      backgroundColor: const Color(0xFF1C1C1E),
                      labelStyle: const TextStyle(color: Colors.white),
                      checkmarkColor: Colors.white,
                    ))
                .toList(),
          ),
          const SizedBox(height: 12),
          const Text('Invite gym-mates',
              style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w600,
                  color: Colors.white70)),
          const SizedBox(height: 6),

          // Gym-mates list
          if (loading)
            const Center(child: CircularProgressIndicator())
          else if (gymMates.isEmpty)
            const Text(
                'No gym-mates yet — challenge will be solo.\n'
                'Share your gym invite code to bring people in.',
                style: TextStyle(color: Colors.white38))
          else
            Expanded(
              child: ListView.builder(
                itemCount: gymMates.length,
                itemBuilder: (_, i) {
                  final f = gymMates[i];
                  final id = f['id'].toString();
                  final isSelected = selected.contains(id);
                  return ListTile(
                    contentPadding: EdgeInsets.zero,
                    leading: CircleAvatar(
                      backgroundColor: Colors.blue.shade800,
                      child: Text(
                        (f['username'] as String? ?? '?')[0].toUpperCase(),
                        style: const TextStyle(color: Colors.white),
                      ),
                    ),
                    title: Text(f['username'] as String? ?? '',
                        style: const TextStyle(color: Colors.white)),
                    trailing: AnimatedContainer(
                      duration: const Duration(milliseconds: 200),
                      width: 26,
                      height: 26,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: isSelected ? Colors.blue : Colors.transparent,
                        border: Border.all(
                          color: isSelected ? Colors.blue : Colors.white38,
                          width: 2,
                        ),
                      ),
                      child: isSelected
                          ? const Icon(Icons.check,
                              size: 16, color: Colors.white)
                          : null,
                    ),
                    onTap: () => onToggleMate(id),
                  );
                },
              ),
            ),

          const SizedBox(height: 16),

          // Coaching and competing are separate; competing is optional.
          SwitchListTile(
            key: const ValueKey('join-as-participant'),
            contentPadding: EdgeInsets.zero,
            value: joinAsParticipant,
            onChanged: onJoinAsParticipantChanged,
            activeColor: Colors.blue,
            title: const Text("I'm taking part too",
                style: TextStyle(color: Colors.white)),
            subtitle: Text(
                joinAsParticipant
                    ? 'You also record your own attempts, like any athlete.'
                    : "You don't record attempts. You can join later.",
                style: const TextStyle(color: Colors.white38)),
          ),

          // Coach's half of the opt-in: allow athletes to share with the gym.
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            value: openToGym,
            onChanged: onOpenToGymChanged,
            activeColor: Colors.blue,
            title: const Text('Let athletes share with the gym',
                style: TextStyle(color: Colors.white)),
            subtitle: const Text(
                'Off: only participants see attempts, after posting their '
                'own that day. On: each athlete can choose to show their '
                'attempt to every gym member.',
                style: TextStyle(color: Colors.white38)),
          ),

          // Start date row
          const Text('Start date',
              style: TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w600,
                  color: Colors.white70)),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                child: GestureDetector(
                  onTap: onStartToday,
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 200),
                    padding: const EdgeInsets.symmetric(vertical: 14),
                    decoration: BoxDecoration(
                      color: _isToday ? Colors.blue : const Color(0xFF1C1C1E),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                          color: _isToday ? Colors.blue : Colors.white12),
                    ),
                    child: const Center(
                      child: Text('Today',
                          style: TextStyle(
                              color: Colors.white,
                              fontWeight: FontWeight.bold)),
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: GestureDetector(
                  onTap: onPickDate,
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 200),
                    padding: const EdgeInsets.symmetric(vertical: 14),
                    decoration: BoxDecoration(
                      color: !_isToday ? Colors.blue : const Color(0xFF1C1C1E),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                          color: !_isToday ? Colors.blue : Colors.white12),
                    ),
                    child: Center(
                      child: Text(
                        _isToday
                            ? 'Pick a date'
                            : DateFormat('MMM d').format(startDate),
                        style: const TextStyle(
                            color: Colors.white, fontWeight: FontWeight.bold),
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
        ],
      ),
    );
  }
}
