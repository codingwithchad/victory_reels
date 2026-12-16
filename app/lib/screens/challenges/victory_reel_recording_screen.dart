import 'package:flutter/material.dart';
import 'package:victoryreelsapp/widgets/victory_reel_recording/victory_reel_camera.dart';
import 'package:victoryreelsapp/screens/challenges/victory_reel_trim_screen.dart';
import 'package:victoryreelsapp/widgets/challenge/demo_video.dart';

class VictoryReelRecordingScreen extends StatefulWidget {
  final String challengeId;
  final String challengeTitle;

  /// Backend challenge_type (Pushups / Squats / Plank) — enables the live
  /// auto-counter when a tracker exists for the exercise.
  final String? exerciseType;

  /// Recording length in seconds, set by the challenge creator.
  final int recordingSeconds;

  /// The coach's depth standard (degrees; null = the app's default).
  final int? depthAngle;

  /// The coach's demo of this movement, if any — one tap away before you go.
  final ChallengeDemo? demo;

  const VictoryReelRecordingScreen({
    super.key,
    required this.challengeId,
    required this.challengeTitle,
    this.exerciseType,
    this.recordingSeconds = 20,
    this.depthAngle,
    this.demo,
  });

  @override
  _VictoryReelRecordingScreenState createState() =>
      _VictoryReelRecordingScreenState();
}

class _VictoryReelRecordingScreenState
    extends State<VictoryReelRecordingScreen> {
  void _onVideoRecorded(
      String videoPath, int? detectedCount, List<double> repTimestamps) {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (context) => VictoryReelTrimScreen(
          videoPath: videoPath,
          challengeId: widget.challengeId,
          challengeTitle: widget.challengeTitle,
          exerciseType: widget.exerciseType,
          detectedCount: detectedCount,
          repTimestamps: repTimestamps,
          recordingSeconds: widget.recordingSeconds,
        ),
      ),
    );
  }

  void _onError(String error) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(error), backgroundColor: Colors.red),
    );
    Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      body: SafeArea(
        child: Column(
          children: [
            // Title section with glossy styling.
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
              child: Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    colors: [
                      Colors.white.withOpacity(0.1),
                      Colors.white.withOpacity(0.05)
                    ],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                  borderRadius: BorderRadius.circular(12),
                  boxShadow: const [
                    BoxShadow(
                      color: Colors.black54,
                      offset: Offset(2, 2),
                      blurRadius: 6,
                    ),
                  ],
                ),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        widget.challengeTitle,
                        textAlign: TextAlign.center,
                        style: const TextStyle(
                          fontSize: 32,
                          color: Colors.white,
                          fontWeight: FontWeight.bold,
                          shadows: [
                            Shadow(
                              offset: Offset(2, 2),
                              blurRadius: 8,
                              color: Colors.black87,
                            ),
                          ],
                        ),
                      ),
                    ),
                    if (widget.demo != null)
                      IconButton(
                        key: const ValueKey('recording-watch-demo'),
                        tooltip: 'Watch the demo',
                        icon: const Icon(Icons.play_circle_outline,
                            color: Colors.white, size: 32),
                        onPressed: () => openDemo(context, widget.demo!),
                      ),
                  ],
                ),
              ),
            ),
            // Framed camera preview.
            Expanded(
              child: Container(
                margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(color: Colors.white70, width: 2),
                  boxShadow: const [
                    BoxShadow(
                      color: Colors.black45,
                      offset: Offset(0, 4),
                      blurRadius: 6,
                    ),
                  ],
                ),
                clipBehavior: Clip.hardEdge,
                child: VictoryReelCamera(
                  onVideoRecorded: _onVideoRecorded,
                  onError: _onError,
                  exerciseType: widget.exerciseType,
                  maxRecordingSeconds: widget.recordingSeconds,
                  depthAngle: widget.depthAngle,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
