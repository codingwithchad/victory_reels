import 'dart:async';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:video_player/video_player.dart';
import 'package:victoryreelsapp/services/api_service.dart';
import 'package:victoryreelsapp/widgets/victory_reel_playback/video_player_widget.dart';
import 'package:victoryreelsapp/screens/challenges/victory_reel_recording_screen.dart';
import 'package:victoryreelsapp/screens/challenges/victory_reel_feed_screen.dart';

/// What's wrong with the count the athlete typed, or null when it's fine.
/// Every attempt needs a number: it is the score.
String? reelCountProblem(String text,
    {required bool isPlank, required int recordingSeconds}) {
  final count = int.tryParse(text.trim());
  if (count == null) {
    return isPlank
        ? 'Enter how many seconds you held.'
        : 'Enter how many reps you did.';
  }
  if (isPlank && count > recordingSeconds) {
    return 'A hold in this challenge is at most $recordingSeconds seconds.';
  }
  return null;
}

class VictoryReelTrimScreen extends StatefulWidget {
  final String videoPath;
  final String challengeId;
  final String challengeTitle;

  /// Backend challenge_type — used to label the auto count and to keep the
  /// tracker active on "Redo".
  final String? exerciseType;

  /// On-device auto count from the recording (reps, or plank hold seconds).
  final int? detectedCount;

  /// Second (since recording start) each rep completed — powers the
  /// animated count during feed playback. Empty for plank / no tracker.
  final List<double> repTimestamps;

  /// Recording length in seconds — kept so "Redo Challenge" uses the same
  /// creator-set duration.
  final int recordingSeconds;

  const VictoryReelTrimScreen({
    super.key,
    required this.videoPath,
    required this.challengeId,
    required this.challengeTitle,
    this.exerciseType,
    this.detectedCount,
    this.repTimestamps = const [],
    this.recordingSeconds = 20,
  });

  @override
  _VictoryReelTrimScreenState createState() => _VictoryReelTrimScreenState();
}

class _VictoryReelTrimScreenState extends State<VictoryReelTrimScreen> {
  late VideoPlayerController _videoController;
  final TextEditingController _captionController = TextEditingController();

  /// User's claimed count — prepopulated by the on-device auto count, but
  /// the athlete can edit it. The coach/judge sees both numbers.
  late final TextEditingController _countController = TextEditingController(
    text: widget.detectedCount?.toString() ?? '',
  );

  bool get _isPlank => widget.exerciseType?.toLowerCase() == 'plank';
  bool _isUploading = false;
  bool _isProcessing = false;
  String? _processingVideoId;
  Timer? _pollTimer;
  bool _isMuted = false;

  /// The coach opened this challenge to the gym, so the athlete may opt in.
  bool _canShareWithGym = false;

  /// The athlete's opt-in. Off by default: privacy first.
  bool _shareWithGym = false;
  String? _selectedMusic;
  final List<String> _musicOptions = [
    "No Music",
    "Epic Beat",
    "Workout Hype",
    "Motivational"
  ];
  final List<String> _stickers = ["🔥", "💪", "🏆", "🎉"];

  @override
  void initState() {
    super.initState();
    _videoController = VideoPlayerController.file(File(widget.videoPath))
      ..initialize().then((_) {
        setState(() {});
        _videoController.play();
      });
    _loadSharePolicy();
  }

  Future<void> _loadSharePolicy() async {
    try {
      final challenge = await ApiService.getChallengeDetails(widget.challengeId);
      if (!mounted) return;
      setState(() => _canShareWithGym = challenge['open_to_gym'] == true);
    } catch (_) {
      // No switch shown: the attempt stays private, which is the safe default.
    }
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    _videoController.dispose();
    _captionController.dispose();
    _countController.dispose();
    super.dispose();
  }

  Future<void> _uploadVideo() async {
    if (widget.exerciseType != null) {
      final problem = reelCountProblem(_countController.text,
          isPlank: _isPlank, recordingSeconds: widget.recordingSeconds);
      if (problem != null) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(problem)));
        return;
      }
    }
    setState(() => _isUploading = true);
    try {
      final result = await ApiService.uploadChallengeVideo(
        challengeId: widget.challengeId,
        videoPath: widget.videoPath,
        caption: _captionController.text,
        detectedReps: widget.detectedCount,
        claimedReps: int.tryParse(_countController.text.trim()),
        repTimestamps:
            widget.repTimestamps.isNotEmpty ? widget.repTimestamps : null,
        shareWithGym: _canShareWithGym && _shareWithGym,
      );
      final videoId = result['id']?.toString();
      if (videoId == null) throw Exception('No video id returned');

      setState(() {
        _isUploading = false;
        _isProcessing = true;
        _processingVideoId = videoId;
      });

      _startPolling(videoId);
    } catch (e) {
      debugPrint("Upload error: $e");
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text("Upload failed: $e"), backgroundColor: Colors.red),
        );
        setState(() => _isUploading = false);
      }
    }
  }

  void _startPolling(String videoId) {
    _pollTimer = Timer.periodic(const Duration(seconds: 3), (_) async {
      if (!mounted) {
        _pollTimer?.cancel();
        return;
      }
      try {
        final status = await ApiService.getVideoStatus(videoId);
        final s = status['status']?.toString();
        if (s == 'PROCESSED') {
          _pollTimer?.cancel();
          if (mounted) {
            ScaffoldMessenger.of(context).showSnackBar(
              const SnackBar(content: Text('Victory Reel is live!')),
            );
            Navigator.pushReplacement(
              context,
              MaterialPageRoute(
                builder: (_) => VictoryReelFeedScreen(challengeId: widget.challengeId),
              ),
            );
          }
        } else if (s == 'FAILED') {
          _pollTimer?.cancel();
          if (mounted) {
            setState(() => _isProcessing = false);
            ScaffoldMessenger.of(context).showSnackBar(
              const SnackBar(
                content: Text('Processing failed. Please try again.'),
                backgroundColor: Colors.red,
              ),
            );
          }
        }
      } catch (_) {
        // Silently retry on polling errors
      }
    });
  }

  void _redoChallenge() {
    // Make sure you have defined '/victory_reel_recording' in MaterialApp routes
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (context) => VictoryReelRecordingScreen(
          challengeId: widget.challengeId,
          challengeTitle: widget.challengeTitle,
          exerciseType: widget.exerciseType,
          recordingSeconds: widget.recordingSeconds,
        ),
      ),
    );
  }

  void _toggleMute() {
    setState(() => _isMuted = !_isMuted);
    _videoController.setVolume(_isMuted ? 0 : 1);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      // We remove the default black background to show a gradient behind everything
      extendBodyBehindAppBar: true,
      appBar: AppBar(
        title: const Text(
          'Edit Victory Reel',
          style: TextStyle(color: Colors.white),
        ),
        backgroundColor: Colors.transparent,
        elevation: 0,
        actions: [
          IconButton(
            icon: Icon(
              _isMuted ? Icons.volume_off : Icons.volume_up,
              color: Colors.white,
            ),
            onPressed: _toggleMute,
          ),
        ],
      ),
      body: SafeArea(
        child: Container(
          // A gradient background so it’s not plain black
          decoration: const BoxDecoration(
            gradient: LinearGradient(
              colors: [Colors.black, Colors.deepPurple, Colors.black],
              begin: Alignment.topCenter,
              end: Alignment.bottomCenter,
            ),
          ),
          child: Column(
            children: [
              // Expanded so the video can take up remaining vertical space
              Expanded(
                child: Center(
                  child: VideoPlayerWidget(controller: _videoController),
                ),
              ),

              // Auto-detected count (assisted counting — judges have final say)
              if (widget.detectedCount != null)
                Padding(
                  padding: const EdgeInsets.only(top: 8.0),
                  child: Chip(
                    backgroundColor: Colors.green.shade700,
                    avatar: const Icon(Icons.fitness_center,
                        color: Colors.white, size: 18),
                    label: Text(
                      _isPlank
                          ? 'Auto count: ${widget.detectedCount}s hold'
                          : 'Auto count: ${widget.detectedCount} reps',
                      style: const TextStyle(
                          color: Colors.white, fontWeight: FontWeight.bold),
                    ),
                  ),
                ),

              // The athlete's own count — prefilled by the auto counter,
              // editable if the machine got it wrong.
              if (widget.exerciseType != null)
                Padding(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 16.0,
                    vertical: 8.0,
                  ),
                  child: TextField(
                    controller: _countController,
                    keyboardType: TextInputType.number,
                    inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                    style: const TextStyle(color: Colors.white),
                    decoration: InputDecoration(
                      labelText: _isPlank
                          ? 'Your hold time (seconds)'
                          : 'Your rep count',
                      labelStyle: const TextStyle(color: Colors.grey),
                      helperText: widget.detectedCount != null
                          ? 'Auto-counted — fix it if we miscounted. Your coach sees the video.'
                          : "We couldn't count this one — enter it yourself. Your coach sees the video.",
                      helperStyle:
                          const TextStyle(color: Colors.grey, fontSize: 11),
                      filled: true,
                      fillColor: Colors.black54,
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(8),
                        borderSide: BorderSide.none,
                      ),
                    ),
                  ),
                ),

              // Caption Input
              Padding(
                padding: const EdgeInsets.symmetric(
                  horizontal: 16.0,
                  vertical: 8.0,
                ),
                child: TextField(
                  controller: _captionController,
                  style: const TextStyle(color: Colors.white),
                  decoration: InputDecoration(
                    hintText: 'Add a caption...',
                    hintStyle: const TextStyle(color: Colors.grey),
                    filled: true,
                    fillColor: Colors.black54,
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(8),
                      borderSide: BorderSide.none,
                    ),
                  ),
                ),
              ),

              // Athlete's half of the opt-in (only offered if the coach
              // opened the challenge to the gym).
              if (_canShareWithGym)
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 16.0),
                  child: SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    value: _shareWithGym,
                    onChanged: (v) => setState(() => _shareWithGym = v),
                    activeColor: Colors.amber,
                    title: const Text('Share with my gym',
                        style: TextStyle(color: Colors.white)),
                    subtitle: const Text(
                        'Every gym member can watch this attempt. Off: only '
                        'challengers who posted today can.',
                        style: TextStyle(color: Colors.white54)),
                  ),
                ),

              // Music Selection
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16.0),
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12.0),
                  decoration: BoxDecoration(
                    color: Colors.black54,
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: DropdownButton<String>(
                    dropdownColor: Colors.black,
                    isExpanded: true,
                    value: _selectedMusic ?? _musicOptions[0],
                    items: _musicOptions.map((String music) {
                      return DropdownMenuItem<String>(
                        value: music,
                        child: Text(
                          music,
                          style: const TextStyle(color: Colors.white),
                        ),
                      );
                    }).toList(),
                    onChanged: (value) {
                      setState(() {
                        _selectedMusic = value;
                      });
                    },
                    underline: const SizedBox(),
                  ),
                ),
              ),

              // Sticker Selection
              const SizedBox(height: 8),
              SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: _stickers.map((sticker) {
                    return GestureDetector(
                      onTap: () => ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(
                            content: Text("Sticker $sticker added (Mock)")),
                      ),
                      child: Padding(
                        padding: const EdgeInsets.all(8.0),
                        child: Text(
                          sticker,
                          style: const TextStyle(fontSize: 32),
                        ),
                      ),
                    );
                  }).toList(),
                ),
              ),

              // Action Buttons
              const SizedBox(height: 12),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                children: [
                  // Redo
                  ElevatedButton(
                    style: ElevatedButton.styleFrom(
                      backgroundColor: Colors.red,
                      padding: const EdgeInsets.symmetric(
                        horizontal: 24,
                        vertical: 12,
                      ),
                    ),
                    onPressed: _redoChallenge,
                    child: const Text(
                      'Redo Challenge',
                      style: TextStyle(color: Colors.white),
                    ),
                  ),

                  // Upload / Processing
                  if (_isProcessing)
                    Column(
                      children: const [
                        SizedBox(
                          height: 22,
                          width: 22,
                          child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2),
                        ),
                        SizedBox(height: 6),
                        Text('Processing…', style: TextStyle(color: Colors.white70, fontSize: 12)),
                      ],
                    )
                  else
                    ElevatedButton(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: Colors.green,
                        padding: const EdgeInsets.symmetric(
                          horizontal: 24,
                          vertical: 12,
                        ),
                      ),
                      onPressed: _isUploading ? null : _uploadVideo,
                      child: _isUploading
                          ? const SizedBox(
                              height: 18,
                              width: 18,
                              child: CircularProgressIndicator(
                                color: Colors.white,
                                strokeWidth: 2,
                              ),
                            )
                          : const Text(
                              'Upload',
                              style: TextStyle(color: Colors.white),
                            ),
                    ),
                ],
              ),
              const SizedBox(height: 16),
            ],
          ),
        ),
      ),
    );
  }
}
