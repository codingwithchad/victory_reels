import 'dart:math' as math;

/// Measures the recording pipeline: how many camera frames arrive, how many
/// reach pose detection, how many are dropped because detection was still
/// busy, and how long detection takes. Used by the debug readout
/// (Profile → Recording → Performance readout) to decide whether the
/// Flutter camera plugin is fast enough or a native camera module is needed.
///
/// Times are passed in (elapsed since the recording started), so the meter
/// has no clock of its own and can be tested.
class CameraPerfMeter {
  /// The live rates cover this much recent time.
  static const Duration window = Duration(seconds: 2);

  final String camera;
  final String cameras;
  final String platform;

  CameraPerfMeter({
    required this.camera,
    required this.cameras,
    required this.platform,
  });

  String resolution = '';
  String format = '';

  int frames = 0;
  int dropped = 0;
  int detections = 0;
  int withPose = 0;
  Duration _lastArrival = Duration.zero;
  Duration _end = Duration.zero;
  Duration longestGap = Duration.zero;
  final List<int> _detectMicros = [];

  // Recent arrivals and detections, for the live rates.
  final List<Duration> _recentFrames = [];
  final List<Duration> _recentDetections = [];

  /// A camera frame arrived at [at].
  void frameArrived(Duration at, {int? width, int? height, String? format}) {
    if (frames > 0) {
      final gap = at - _lastArrival;
      if (gap > longestGap) longestGap = gap;
    }
    if (width != null && height != null) resolution = '${width}x$height';
    if (format != null) this.format = format;
    frames++;
    _lastArrival = at;
    _end = at;
    _recentFrames.add(at);
    _trim(_recentFrames, at);
  }

  /// The frame that just arrived was skipped: detection was still busy.
  void frameDropped() => dropped++;

  /// Detection on one frame finished at [at] and took [took] (including
  /// copying the frame to the detector).
  void detected(Duration at, Duration took, {required bool foundPose}) {
    detections++;
    if (foundPose) withPose++;
    _detectMicros.add(took.inMicroseconds);
    if (at > _end) _end = at;
    _recentDetections.add(at);
    _trim(_recentDetections, at);
  }

  void _trim(List<Duration> times, Duration now) {
    while (times.isNotEmpty && now - times.first > window) {
      times.removeAt(0);
    }
  }

  static double _perSecond(List<Duration> times) {
    if (times.length < 2) return 0;
    final span = times.last - times.first;
    if (span <= Duration.zero) return 0;
    return (times.length - 1) *
        Duration.microsecondsPerSecond /
        span.inMicroseconds;
  }

  /// Camera frames per second, over the last [window].
  double get liveFrameRate => _perSecond(_recentFrames);

  /// Poses detected per second, over the last [window].
  double get liveDetectionRate => _perSecond(_recentDetections);

  double get lastDetectMs =>
      _detectMicros.isEmpty ? 0 : _detectMicros.last / 1000;

  double get averageDetectMs => _detectMicros.isEmpty
      ? 0
      : _detectMicros.reduce((a, b) => a + b) / _detectMicros.length / 1000;

  /// 95th percentile detection time: the slow frames that cause stutter.
  double get p95DetectMs {
    if (_detectMicros.isEmpty) return 0;
    final sorted = [..._detectMicros]..sort();
    final i = math.min(sorted.length - 1, (sorted.length * 0.95).floor());
    return sorted[i] / 1000;
  }

  double get dropPercent => frames == 0 ? 0 : dropped * 100 / frames;

  /// Lines for the live overlay.
  List<String> get liveLines => [
        '$platform · $camera · $resolution $format',
        'camera ${liveFrameRate.toStringAsFixed(1)} fps · '
            'poses ${liveDetectionRate.toStringAsFixed(1)}/s',
        'detect ${lastDetectMs.toStringAsFixed(0)} ms '
            '(avg ${averageDetectMs.toStringAsFixed(0)}, '
            'p95 ${p95DetectMs.toStringAsFixed(0)})',
        'dropped $dropped/$frames (${dropPercent.toStringAsFixed(0)}%) · '
            'gap ${longestGap.inMilliseconds} ms',
      ];

  CameraPerfSummary summary() {
    final seconds = _end.inMicroseconds / Duration.microsecondsPerSecond;
    return CameraPerfSummary(
      platform: platform,
      camera: camera,
      cameras: cameras,
      resolution: resolution,
      format: format,
      seconds: seconds,
      frames: frames,
      dropped: dropped,
      detections: detections,
      withPose: withPose,
      averageDetectMs: averageDetectMs,
      p95DetectMs: p95DetectMs,
      longestGapMs: longestGap.inMilliseconds,
    );
  }
}

/// One recording's numbers, kept on the device so they can be read (and
/// copied) after the recording ends.
class CameraPerfSummary {
  final String platform;
  final String camera;
  final String cameras;
  final String resolution;
  final String format;
  final double seconds;
  final int frames;
  final int dropped;
  final int detections;
  final int withPose;
  final double averageDetectMs;
  final double p95DetectMs;
  final int longestGapMs;
  final String? recordedAt;

  const CameraPerfSummary({
    required this.platform,
    required this.camera,
    required this.cameras,
    required this.resolution,
    required this.format,
    required this.seconds,
    required this.frames,
    required this.dropped,
    required this.detections,
    required this.withPose,
    required this.averageDetectMs,
    required this.p95DetectMs,
    required this.longestGapMs,
    this.recordedAt,
  });

  double get frameRate => seconds > 0 ? frames / seconds : 0;
  double get detectionRate => seconds > 0 ? detections / seconds : 0;
  double get dropPercent => frames == 0 ? 0 : dropped * 100 / frames;

  /// Plain text, for the settings screen and for pasting into a chat.
  String get text => [
        'Recording performance${recordedAt != null ? ' ($recordedAt)' : ''}',
        'Platform: $platform',
        'Camera: $camera, $resolution $format',
        'Cameras offered: $cameras',
        'Length: ${seconds.toStringAsFixed(1)} s',
        'Camera frames: $frames (${frameRate.toStringAsFixed(1)} fps)',
        'Poses detected: $detections (${detectionRate.toStringAsFixed(1)}/s), '
            '$withPose with a person',
        'Dropped while busy: $dropped (${dropPercent.toStringAsFixed(0)}%)',
        'Detection time: avg ${averageDetectMs.toStringAsFixed(0)} ms, '
            'p95 ${p95DetectMs.toStringAsFixed(0)} ms',
        'Longest gap between frames: $longestGapMs ms',
      ].join('\n');

  Map<String, dynamic> toJson() => {
        'platform': platform,
        'camera': camera,
        'cameras': cameras,
        'resolution': resolution,
        'format': format,
        'seconds': seconds,
        'frames': frames,
        'dropped': dropped,
        'detections': detections,
        'with_pose': withPose,
        'average_detect_ms': averageDetectMs,
        'p95_detect_ms': p95DetectMs,
        'longest_gap_ms': longestGapMs,
        if (recordedAt != null) 'recorded_at': recordedAt,
      };

  factory CameraPerfSummary.fromJson(Map<String, dynamic> json) =>
      CameraPerfSummary(
        platform: json['platform'] ?? '',
        camera: json['camera'] ?? '',
        cameras: json['cameras'] ?? '',
        resolution: json['resolution'] ?? '',
        format: json['format'] ?? '',
        seconds: (json['seconds'] as num?)?.toDouble() ?? 0,
        frames: json['frames'] ?? 0,
        dropped: json['dropped'] ?? 0,
        detections: json['detections'] ?? 0,
        withPose: json['with_pose'] ?? 0,
        averageDetectMs: (json['average_detect_ms'] as num?)?.toDouble() ?? 0,
        p95DetectMs: (json['p95_detect_ms'] as num?)?.toDouble() ?? 0,
        longestGapMs: json['longest_gap_ms'] ?? 0,
        recordedAt: json['recorded_at'],
      );
}
