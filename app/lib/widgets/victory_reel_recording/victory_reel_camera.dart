import 'dart:async';
import 'dart:io';
import 'dart:math' as math;
import 'package:flutter/material.dart';
import 'package:camera/camera.dart';
import 'package:google_mlkit_pose_detection/google_mlkit_pose_detection.dart';
import 'countdown_timer.dart';
import 'recording_button.dart';
import 'package:flutter/services.dart';

import 'package:victoryreelsapp/services/camera_perf.dart';
import 'package:victoryreelsapp/services/cue_player.dart';
import 'package:victoryreelsapp/services/exercise_tracker.dart';
import 'package:victoryreelsapp/services/recording_settings.dart';
import 'depth_gauge.dart';

class VictoryReelCamera extends StatefulWidget {
  /// Called with the recorded file and the auto-detected count
  /// (reps, or plank hold seconds). [detectedCount] is null when the
  /// challenge type has no tracker or nothing was detected.
  /// [repTimestamps] holds the second (since recording start) each rep
  /// completed — used to animate the count during playback. Empty for
  /// plank or when there's no tracker.
  final Function(
          String videoPath, int? detectedCount, List<double> repTimestamps)
      onVideoRecorded;
  final Function(String error) onError;

  /// Backend challenge_type (Pushups / Squats / Plank) — selects the tracker.
  final String? exerciseType;

  /// Recording length set by the challenge creator (seconds).
  final int maxRecordingSeconds;

  /// The coach's depth standard (degrees; null = the app's default).
  final int? depthAngle;

  const VictoryReelCamera({
    super.key,
    required this.onVideoRecorded,
    required this.onError,
    this.exerciseType,
    this.maxRecordingSeconds = 20,
    this.depthAngle,
  });

  @override
  _VictoryReelCameraState createState() => _VictoryReelCameraState();
}

class _VictoryReelCameraState extends State<VictoryReelCamera> {
  CameraController? _cameraController;
  Matrix4 _transform = Matrix4.identity();

  /// Get-ready window after tapping record: enough time to set the phone
  /// down, step back, and get the whole body in frame. The last 3 seconds
  /// render as the big 3-2-1.
  static const int _getReadySeconds = 10;

  bool _isRecording = false;
  bool _isCountdownActive = false;
  bool _showGo = false;
  Timer? _countdownTimer;
  Timer? _goTimer;
  Timer? _recordingTimer;
  int _remainingTime = _getReadySeconds;
  int _recordingDuration = 0;
  late final int maxRecordingTime =
      widget.maxRecordingSeconds > 0 ? widget.maxRecordingSeconds : 20;

  // — On-device pose detection (assisted rep counting) —
  ExerciseTracker? _tracker;
  PoseDetector? _poseDetector;
  bool _isDetecting = false;
  DateTime? _recordingStartedAt;
  String _liveCount = '';

  // Live depth gauge + sound cues (both can be turned off in settings).
  RecordingSettings _settings = const RecordingSettings();
  GaugeReading? _gauge;
  CuePlayer? _cues;

  // Developer performance readout (Profile → Recording). Off by default.
  CameraPerfMeter? _perf;
  final Stopwatch _perfClock = Stopwatch();
  Timer? _perfTimer;
  String _camerasOffered = '';

  static const _orientations = {
    DeviceOrientation.portraitUp: 0,
    DeviceOrientation.landscapeLeft: 90,
    DeviceOrientation.portraitDown: 180,
    DeviceOrientation.landscapeRight: 270,
  };

  @override
  void initState() {
    super.initState();
    _tracker = ExerciseTracker.forChallengeType(widget.exerciseType,
        depthAngle: widget.depthAngle);
    if (_tracker != null) {
      _poseDetector = PoseDetector(
        options: PoseDetectorOptions(mode: PoseDetectionMode.stream),
      );
    }
    _loadSettings();
    _initializeCamera();
  }

  Future<void> _loadSettings() async {
    final settings = await RecordingSettings.load();
    if (!mounted) return;
    setState(() => _settings = settings);
    if (settings.soundCues && _tracker?.gauge != null) {
      final cues = CuePlayer();
      await cues.init();
      if (mounted) {
        _cues = cues;
      } else {
        cues.dispose();
      }
    }
  }

  Future<void> _initializeCamera() async {
    try {
      final cameras = await availableCameras();
      // For the performance readout: which lenses the plugin exposes.
      final lenses =
          cameras.map((c) => '${c.name} (${c.lensDirection.name})').join(', ');
      _camerasOffered = '${cameras.length}: $lenses';
      final frontCamera = cameras.firstWhere(
        (cam) => cam.lensDirection == CameraLensDirection.front,
      );

      _cameraController = CameraController(
        frontCamera,
        ResolutionPreset.veryHigh,
        enableAudio: true,
        // Formats ML Kit can consume directly.
        imageFormatGroup: Platform.isAndroid
            ? ImageFormatGroup.nv21
            : ImageFormatGroup.bgra8888,
      );

      await _cameraController!.initialize();

      // ✅ Lock orientation so recorded video stays upright
      await _cameraController!
          .lockCaptureOrientation(DeviceOrientation.portraitUp);

      await _updateTransform();

      if (mounted) setState(() {});
    } catch (e) {
      widget.onError("Failed to initialize camera: $e");
    }
  }

  Future<void> _updateTransform() async {
    if (_cameraController == null || !_cameraController!.value.isInitialized) {
      return;
    }

    final camera = _cameraController!.description;
    final isFront = camera.lensDirection == CameraLensDirection.front;

    if (isFront) {
      _transform = _transform..rotateY(math.pi); // Flip horizontally
    }

    if (mounted) {
      setState(() {});
    }
  }

  void _startCountdown() {
    setState(() {
      _isCountdownActive = true;
      _remainingTime = _getReadySeconds;
    });
    _countdownTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      setState(() => _remainingTime--);
      if (_remainingTime == 0) {
        timer.cancel();
        setState(() {
          _isCountdownActive = false;
          _showGo = true;
        });
        // "GO!" flashes briefly as recording starts.
        _goTimer = Timer(const Duration(milliseconds: 900), () {
          if (mounted) setState(() => _showGo = false);
        });
        _startRecording();
      }
    });
  }

  void _cancelCountdown() {
    _countdownTimer?.cancel();
    setState(() => _isCountdownActive = false);
  }

  Future<void> _startRecording() async {
    if (_isRecording || _cameraController == null) return;
    setState(() => _isRecording = true);

    try {
      _recordingStartedAt = DateTime.now();
      _startPerf();
      await _cameraController!.startVideoRecording(
        onAvailable: _poseDetector == null ? null : _onFrameAvailable,
      );

      _recordingDuration = 0;
      _recordingTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
        setState(() => _recordingDuration++);
        if (_recordingDuration >= maxRecordingTime) {
          timer.cancel();
          _stopRecording();
        }
      });
    } catch (e) {
      widget.onError("Failed to start recording: $e");
      _stopRecording(); // Ensure cleanup
    }
  }

  /// Runs pose detection on frames while recording. Frames that arrive while
  /// a detection is already in flight are dropped — counting only needs a
  /// handful of poses per second.
  Future<void> _onFrameAvailable(CameraImage image) async {
    final perf = _perf;
    perf?.frameArrived(_perfClock.elapsed,
        width: image.width,
        height: image.height,
        format: image.format.group.name);
    if (_isDetecting) perf?.frameDropped();
    if (_isDetecting || !_isRecording || _poseDetector == null) return;
    _isDetecting = true;
    try {
      final inputImage = _inputImageFromCameraImage(image);
      if (inputImage == null) return;
      final started = _perfClock.elapsed;
      final poses = await _poseDetector!.processImage(inputImage);
      final finished = _perfClock.elapsed;
      perf?.detected(finished, finished - started, foundPose: poses.isNotEmpty);
      if (poses.isEmpty || _recordingStartedAt == null) return;

      final event = _tracker!.update(
        poses.first,
        DateTime.now().difference(_recordingStartedAt!),
      );
      if (event != null) _cues?.play(event);
      final text = _tracker!.displayText;
      if (mounted) {
        setState(() {
          _liveCount = text;
          _gauge = _tracker!.gauge;
        });
      }
    } catch (_) {
      // Pose detection is best-effort; never interrupt the recording.
    } finally {
      _isDetecting = false;
    }
  }

  InputImage? _inputImageFromCameraImage(CameraImage image) {
    final controller = _cameraController;
    if (controller == null) return null;
    final camera = controller.description;
    final sensorOrientation = camera.sensorOrientation;

    InputImageRotation? rotation;
    if (Platform.isIOS) {
      rotation = InputImageRotationValue.fromRawValue(sensorOrientation);
    } else {
      var rotationCompensation =
          _orientations[controller.value.deviceOrientation];
      if (rotationCompensation == null) return null;
      if (camera.lensDirection == CameraLensDirection.front) {
        rotationCompensation = (sensorOrientation + rotationCompensation) % 360;
      } else {
        rotationCompensation =
            (sensorOrientation - rotationCompensation + 360) % 360;
      }
      rotation = InputImageRotationValue.fromRawValue(rotationCompensation);
    }
    if (rotation == null) return null;

    final format = InputImageFormatValue.fromRawValue(image.format.raw);
    if (format == null ||
        (Platform.isAndroid && format != InputImageFormat.nv21) ||
        (Platform.isIOS && format != InputImageFormat.bgra8888)) {
      return null;
    }
    if (image.planes.length != 1) return null;
    final plane = image.planes.first;

    return InputImage.fromBytes(
      bytes: plane.bytes,
      metadata: InputImageMetadata(
        size: Size(image.width.toDouble(), image.height.toDouble()),
        rotation: rotation,
        format: format,
        bytesPerRow: plane.bytesPerRow,
      ),
    );
  }

  void _startPerf() {
    if (!_settings.perfReadout || _cameraController == null) return;
    _perf = CameraPerfMeter(
      camera: _cameraController!.description.name,
      cameras: _camerasOffered,
      platform: Platform.operatingSystem,
    );
    _perfClock
      ..reset()
      ..start();
    // Refresh the overlay twice a second, even when no pose is found.
    _perfTimer = Timer.periodic(const Duration(milliseconds: 500), (_) {
      if (mounted) setState(() {});
    });
  }

  void _finishPerf() {
    _perfTimer?.cancel();
    _perfTimer = null;
    _perfClock.stop();
    final perf = _perf;
    if (perf == null) return;
    final s = perf.summary();
    final summary = CameraPerfSummary.fromJson({
      ...s.toJson(),
      'recorded_at': DateTime.now().toIso8601String().substring(0, 16),
    });
    debugPrint(summary.text);
    RecordingSettings.saveLastPerf(summary);
  }

  Future<void> _stopRecording() async {
    if (!_isRecording || _cameraController == null) return;
    setState(() => _isRecording = false);
    _recordingTimer?.cancel();
    _finishPerf();

    try {
      final videoFile = await _cameraController!.stopVideoRecording();
      await _cameraController!.dispose(); // Release buffer
      _cameraController = null;

      final detected = _tracker?.result;
      if (mounted) {
        widget.onVideoRecorded(
          videoFile.path,
          (detected != null && detected > 0) ? detected : null,
          _tracker?.repTimestamps ?? const [],
        );
      }
    } catch (e) {
      widget.onError("Failed to stop recording: $e");
    }
  }

  @override
  void dispose() {
    SystemChrome.setPreferredOrientations(DeviceOrientation.values); // Reset
    _countdownTimer?.cancel();
    _goTimer?.cancel();
    _recordingTimer?.cancel();
    _perfTimer?.cancel();
    _cameraController?.dispose();
    _poseDetector?.close();
    _cues?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_cameraController == null || !_cameraController!.value.isInitialized) {
      return const Center(child: CircularProgressIndicator());
    }

    return Stack(
      children: [
        Center(
          child: FittedBox(
            fit: BoxFit.cover,
            clipBehavior: Clip.hardEdge,
            child: SizedBox(
              width: _cameraController!.value.previewSize!.height,
              height: _cameraController!.value.previewSize!.width,
              child: CameraPreview(_cameraController!),
            ),
          ),
        ),
        if (_isCountdownActive)
          Center(
            child: CountdownTimer(
              remainingTime: _remainingTime,
              instruction: _remainingTime > 3
                  ? 'Step back — get your WHOLE body in frame'
                  : null,
            ),
          ),
        if (_showGo)
          const Center(
            child: Text(
              'GO!',
              style: TextStyle(
                fontSize: 110,
                color: Colors.greenAccent,
                fontWeight: FontWeight.bold,
                shadows: [
                  Shadow(
                      offset: Offset(2, 2),
                      blurRadius: 10,
                      color: Colors.black),
                ],
              ),
            ),
          ),
        // Time remaining (counts down to zero).
        if (_isRecording)
          Positioned(
            top: 60,
            left: 0,
            right: 0,
            child: Center(
              child: Text(
                '${maxRecordingTime - _recordingDuration}s left',
                style: const TextStyle(
                  color: Colors.redAccent,
                  fontSize: 24,
                  fontWeight: FontWeight.bold,
                  shadows: [
                    Shadow(
                        offset: Offset(1, 1),
                        blurRadius: 8,
                        color: Colors.black),
                  ],
                ),
              ),
            ),
          ),
        // Live auto-count overlay (assisted counting).
        if (_isRecording && _tracker != null && _liveCount.isNotEmpty)
          Positioned(
            top: 100,
            left: 0,
            right: 0,
            child: Center(
              child: Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 20, vertical: 8),
                decoration: BoxDecoration(
                  color: Colors.black45,
                  borderRadius: BorderRadius.circular(30),
                ),
                child: Text(
                  _liveCount,
                  style: const TextStyle(
                    color: Colors.greenAccent,
                    fontSize: 48,
                    fontWeight: FontWeight.bold,
                    shadows: [
                      Shadow(
                          offset: Offset(1, 1),
                          blurRadius: 8,
                          color: Colors.black),
                    ],
                  ),
                ),
              ),
            ),
          ),
        // Developer performance readout.
        if (_isRecording && _perf != null)
          Positioned(
            top: 40,
            left: 8,
            child: IgnorePointer(
              child: Container(
                padding: const EdgeInsets.all(6),
                color: Colors.black54,
                child: Text(
                  _perf!.liveLines.join('\n'),
                  style: const TextStyle(
                      color: Colors.white,
                      fontFamily: 'monospace',
                      fontSize: 11),
                ),
              ),
            ),
          ),
        // Live up/down depth gauge, like the talk's slide clips.
        if (_isRecording && _settings.depthGauge && _gauge != null)
          Positioned(
            top: 170,
            bottom: 220,
            right: 12,
            child: DepthGauge(reading: _gauge!),
          ),
        Positioned(
          bottom: 100,
          left: 0,
          right: 0,
          child: Center(
            child: Stack(
              alignment: Alignment.center,
              children: [
                if (_isRecording)
                  SizedBox(
                    width: 100,
                    height: 100,
                    child: CircularProgressIndicator(
                      value: _recordingDuration / maxRecordingTime,
                      strokeWidth: 8,
                      backgroundColor: Colors.white24,
                      valueColor:
                          const AlwaysStoppedAnimation<Color>(Colors.redAccent),
                    ),
                  ),
                RecordingButton(
                  isRecording: _isRecording,
                  onPressed: _isRecording
                      ? _stopRecording
                      : _isCountdownActive
                          ? _cancelCountdown
                          : _startCountdown,
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}
