import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:victoryreelsapp/models/victory_reel.dart';
import 'package:victoryreelsapp/services/api_service.dart';
import 'package:victoryreelsapp/screens/challenges/victory_reel_feed_screen.dart'
    show VictoryReelCard;

/// The gym feed, newest first, browsed reels-style. Shows what the server
/// lets this member see: reels from their own challenges (locked until they
/// post today) plus attempts the coach and athlete chose to share with the gym.
class GymFeedScreen extends StatefulWidget {
  const GymFeedScreen({super.key});

  @override
  State<GymFeedScreen> createState() => _GymFeedScreenState();
}

class _GymFeedScreenState extends State<GymFeedScreen> {
  bool _loading = true;
  String? _error;
  Map<String, dynamic>? _gym; // MVP: one gym per user
  List<VictoryReel> _reels = [];

  final TextEditingController _inviteCodeController = TextEditingController();
  final TextEditingController _gymNameController = TextEditingController();

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _inviteCodeController.dispose();
    _gymNameController.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final gyms = await ApiService.fetchMyGyms();
      if (gyms.isEmpty) {
        setState(() {
          _gym = null;
          _reels = [];
          _loading = false;
        });
        return;
      }
      final gym = gyms.first as Map<String, dynamic>;
      final reels = await ApiService.fetchGymVictoryReels(gym['id']);
      setState(() {
        _gym = gym;
        _reels = reels
            .map((e) => VictoryReel.fromJson(e as Map<String, dynamic>))
            .toList();
        _loading = false;
      });
    } catch (e) {
      setState(() {
        _error = 'Failed to load gym feed.';
        _loading = false;
      });
    }
  }

  Future<void> _joinGym() async {
    final code = _inviteCodeController.text.trim();
    if (code.isEmpty) return;
    try {
      await ApiService.joinGym(code);
      _inviteCodeController.clear();
      await _load();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Could not join — check the invite code.'),
            backgroundColor: Colors.red,
          ),
        );
      }
    }
  }

  Future<void> _createGym() async {
    final name = _gymNameController.text.trim();
    if (name.isEmpty) return;
    try {
      await ApiService.createGym(name);
      _gymNameController.clear();
      await _load();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('Could not create gym: $e'),
            backgroundColor: Colors.red,
          ),
        );
      }
    }
  }

  /// Shown when the user isn't in a gym yet: join by invite code, or (for
  /// gym owners) create one.
  Widget _noGymView() {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const SizedBox(height: 40),
          const Icon(Icons.fitness_center, size: 72, color: Colors.white38),
          const SizedBox(height: 16),
          const Text(
            'Join your gym',
            textAlign: TextAlign.center,
            style: TextStyle(
                fontSize: 26, fontWeight: FontWeight.bold, color: Colors.white),
          ),
          const SizedBox(height: 8),
          const Text(
            'Enter the invite code from your gym to find and join its challenges.',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 15, color: Colors.white70),
          ),
          const SizedBox(height: 24),
          TextField(
            controller: _inviteCodeController,
            textCapitalization: TextCapitalization.characters,
            inputFormatters: [
              FilteringTextInputFormatter.allow(RegExp(r'[a-zA-Z0-9]')),
            ],
            style: const TextStyle(color: Colors.white, letterSpacing: 2),
            decoration: InputDecoration(
              labelText: 'Invite code',
              labelStyle: const TextStyle(color: Colors.grey),
              filled: true,
              fillColor: Colors.black45,
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(8),
                borderSide: BorderSide.none,
              ),
            ),
          ),
          const SizedBox(height: 12),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: Colors.blue.shade800,
              padding: const EdgeInsets.symmetric(vertical: 14),
            ),
            onPressed: _joinGym,
            child: const Text('Join Gym',
                style: TextStyle(
                    color: Colors.white, fontWeight: FontWeight.bold)),
          ),
          const SizedBox(height: 40),
          const Divider(color: Colors.white24),
          const SizedBox(height: 12),
          const Text(
            'Run a gym? Set it up here.',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 15, color: Colors.white70),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _gymNameController,
            style: const TextStyle(color: Colors.white),
            decoration: InputDecoration(
              labelText: 'Gym name',
              labelStyle: const TextStyle(color: Colors.grey),
              filled: true,
              fillColor: Colors.black45,
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(8),
                borderSide: BorderSide.none,
              ),
            ),
          ),
          const SizedBox(height: 12),
          OutlinedButton(
            style: OutlinedButton.styleFrom(
              side: const BorderSide(color: Colors.white54),
              padding: const EdgeInsets.symmetric(vertical: 14),
            ),
            onPressed: _createGym,
            child: const Text('Create Gym',
                style: TextStyle(color: Colors.white70)),
          ),
        ],
      ),
    );
  }

  Widget _feedView() {
    if (_reels.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text(
            'No Victory Reels at ${_gym!['name']} yet.\nJoin a challenge and post the first one!',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 20, color: Colors.grey[400]),
          ),
        ),
      );
    }
    return PageView.builder(
      scrollDirection: Axis.vertical,
      itemCount: _reels.length,
      itemBuilder: (context, index) => VictoryReelCard(reel: _reels[index]),
    );
  }

  @override
  Widget build(BuildContext context) {
    final inviteCode = _gym?['invite_code']?.toString();
    return Scaffold(
      backgroundColor: Colors.black,
      appBar: AppBar(
        backgroundColor: Colors.blue.shade800,
        title: Text(
          _gym != null ? _gym!['name'] : 'Gym Feed',
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
        actions: [
          if (inviteCode != null)
            IconButton(
              icon: const Icon(Icons.person_add_alt_1),
              tooltip: 'Share invite code',
              onPressed: () {
                Clipboard.setData(ClipboardData(text: inviteCode));
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(
                    content: Text('Invite code $inviteCode copied — share it '
                        'with your gym-mates!'),
                  ),
                );
              },
            ),
          IconButton(
            icon: const Icon(Icons.refresh),
            tooltip: 'Refresh',
            onPressed: _load,
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Text(_error!, style: const TextStyle(color: Colors.red)),
                      const SizedBox(height: 10),
                      ElevatedButton(
                          onPressed: _load, child: const Text('Retry')),
                    ],
                  ),
                )
              : _gym == null
                  ? _noGymView()
                  : _feedView(),
    );
  }
}
