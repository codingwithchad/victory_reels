import 'dart:math' as math;

import 'package:google_mlkit_pose_detection/google_mlkit_pose_detection.dart';

/// Minimum landmark confidence before we trust a joint position.
const double _minLikelihood = 0.5;

/// Angle (in degrees, 0–180) at vertex [b] formed by segments b→a and b→c.
/// Joint angles are rotation-invariant, so counting works whether the camera
/// is side-on, head-on, high, or low.
double jointAngle(PoseLandmark a, PoseLandmark b, PoseLandmark c) {
  final ab = math.atan2(a.y - b.y, a.x - b.x);
  final cb = math.atan2(c.y - b.y, c.x - b.x);
  var deg = ((ab - cb) * 180 / math.pi).abs();
  if (deg > 180) deg = 360 - deg;
  return deg;
}

/// Average of the left/right joint angle, using whichever side(s) the
/// detector can see with confidence. Returns null when neither side is
/// visible well enough.
double? _bilateralAngle(
  Pose pose,
  PoseLandmarkType leftA,
  PoseLandmarkType leftB,
  PoseLandmarkType leftC,
  PoseLandmarkType rightA,
  PoseLandmarkType rightB,
  PoseLandmarkType rightC,
) {
  double? side(PoseLandmarkType ta, PoseLandmarkType tb, PoseLandmarkType tc) {
    final a = pose.landmarks[ta];
    final b = pose.landmarks[tb];
    final c = pose.landmarks[tc];
    if (a == null || b == null || c == null) return null;
    if (a.likelihood < _minLikelihood ||
        b.likelihood < _minLikelihood ||
        c.likelihood < _minLikelihood) {
      return null;
    }
    return jointAngle(a, b, c);
  }

  final left = side(leftA, leftB, leftC);
  final right = side(rightA, rightB, rightC);
  if (left != null && right != null) return (left + right) / 2;
  return left ?? right;
}

/// Base class for on-device exercise tracking during a Victory Reel
/// recording. Feed it poses as frames arrive; read [result] when done.
///
/// This is *assisted counting* — pose estimation can misfire with bad
/// lighting or framing, so the human judge stays the referee.
abstract class ExerciseTracker {
  /// Update with the latest detected pose. [elapsed] is time since
  /// recording started.
  void update(Pose pose, Duration elapsed);

  /// Final value to store: reps for pushups/squats, hold seconds for plank.
  int get result;

  /// Live overlay text shown while recording.
  String get displayText;

  /// Short label describing what [result] means (for the trim screen).
  String get resultLabel;

  /// Seconds (since recording start) at which each rep completed, in order.
  /// Empty when the exercise has no discrete reps (e.g. plank). Used to
  /// animate the count ticking up in sync during playback.
  List<double> get repTimestamps => const [];

  /// Returns a tracker for the given backend challenge_type, or null when
  /// the exercise has no tracker yet (recording still works, just no count).
  static ExerciseTracker? forChallengeType(String? challengeType) {
    switch (challengeType?.toLowerCase()) {
      case 'pushups':
        return PushupCounter();
      case 'squats':
        return SquatCounter();
      case 'plank':
        return PlankTimer();
      default:
        return null;
    }
  }
}

/// Counts a rep on the transition bottom → top of the movement, tracked via
/// a joint angle with hysteresis (two thresholds) to avoid double counting.
abstract class _RepCounter extends ExerciseTracker {
  _RepCounter({required this.downThreshold, required this.upThreshold});

  /// Angle below this means the athlete is in the "down" position.
  final double downThreshold;

  /// Angle above this means the athlete is back "up" — completes a rep.
  final double upThreshold;

  int _count = 0;
  bool _isDown = false;
  final List<double> _repTimestamps = [];

  double? angleFor(Pose pose);

  @override
  void update(Pose pose, Duration elapsed) {
    final angle = angleFor(pose);
    if (angle == null) return;
    if (angle < downThreshold) {
      _isDown = true;
    } else if (angle > upThreshold && _isDown) {
      _isDown = false;
      _count++;
      _repTimestamps.add(elapsed.inMilliseconds / 1000.0);
    }
  }

  @override
  List<double> get repTimestamps => List.unmodifiable(_repTimestamps);

  @override
  int get result => _count;

  @override
  String get displayText => '$_count';

  @override
  String get resultLabel => 'reps';
}

/// Pushups: elbow angle (shoulder–elbow–wrist). Down < 95°, up > 155°.
class PushupCounter extends _RepCounter {
  PushupCounter() : super(downThreshold: 95, upThreshold: 155);

  @override
  double? angleFor(Pose pose) => _bilateralAngle(
        pose,
        PoseLandmarkType.leftShoulder,
        PoseLandmarkType.leftElbow,
        PoseLandmarkType.leftWrist,
        PoseLandmarkType.rightShoulder,
        PoseLandmarkType.rightElbow,
        PoseLandmarkType.rightWrist,
      );
}

/// Squats: knee angle (hip–knee–ankle). Down < 110°, up > 160°.
class SquatCounter extends _RepCounter {
  SquatCounter() : super(downThreshold: 110, upThreshold: 160);

  @override
  double? angleFor(Pose pose) => _bilateralAngle(
        pose,
        PoseLandmarkType.leftHip,
        PoseLandmarkType.leftKnee,
        PoseLandmarkType.leftAnkle,
        PoseLandmarkType.rightHip,
        PoseLandmarkType.rightKnee,
        PoseLandmarkType.rightAnkle,
      );
}

/// Plank: accumulates hold time while the body stays straight — hip angle
/// (shoulder–hip–ankle) above 155°. Straightness is rotation-invariant, so
/// camera placement doesn't matter. Result is the longest continuous hold
/// in whole seconds.
class PlankTimer extends ExerciseTracker {
  static const double _straightThreshold = 155;

  Duration _bestHold = Duration.zero;
  Duration? _holdStartedAt;
  Duration _lastElapsed = Duration.zero;

  Duration get _currentHold =>
      _holdStartedAt == null ? Duration.zero : _lastElapsed - _holdStartedAt!;

  @override
  void update(Pose pose, Duration elapsed) {
    _lastElapsed = elapsed;
    final angle = _bilateralAngle(
      pose,
      PoseLandmarkType.leftShoulder,
      PoseLandmarkType.leftHip,
      PoseLandmarkType.leftAnkle,
      PoseLandmarkType.rightShoulder,
      PoseLandmarkType.rightHip,
      PoseLandmarkType.rightAnkle,
    );

    final isStraight = angle != null && angle > _straightThreshold;
    if (isStraight) {
      _holdStartedAt ??= elapsed;
      if (_currentHold > _bestHold) _bestHold = _currentHold;
    } else {
      _holdStartedAt = null;
    }
  }

  @override
  int get result => _bestHold.inSeconds;

  @override
  String get displayText {
    final held = _currentHold > Duration.zero ? _currentHold : _bestHold;
    return '${held.inSeconds}s';
  }

  @override
  String get resultLabel => 'second hold';
}
