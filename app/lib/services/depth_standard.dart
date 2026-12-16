/// The depth standard a coach sets per challenge: the joint angle (degrees)
/// an athlete must get below for a rep to count. Mirrors
/// `Challenge.DEFAULT_DEPTH_ANGLES` / `DEPTH_ANGLE_RANGES` /
/// `LOCKOUT_ANGLES` in backend/api/models/challenge.py — keep them in step.
class DepthStandard {
  final String movement;

  /// Which joint the angle is measured at, for labels.
  final String joint;
  final int defaultAngle;
  final int minAngle;
  final int maxAngle;

  /// Angle above which the athlete is back "up" (completes a rep).
  final int lockoutAngle;

  /// Named settings a coach can pick instead of dragging a slider.
  final List<DepthPreset> presets;

  const DepthStandard({
    required this.movement,
    required this.joint,
    required this.defaultAngle,
    required this.minAngle,
    required this.maxAngle,
    required this.lockoutAngle,
    required this.presets,
  });

  static const pushups = DepthStandard(
    movement: 'Pushups',
    joint: 'elbow',
    defaultAngle: 95,
    minAngle: 60,
    maxAngle: 140,
    lockoutAngle: 155,
    presets: [
      DepthPreset('Easier', 110, 'Elbows bend past 110°'),
      DepthPreset('Standard', 95, 'Upper arms about level with the floor'),
      DepthPreset('Strict', 80, 'Chest close to the floor'),
    ],
  );

  static const squats = DepthStandard(
    movement: 'Squats',
    joint: 'knee',
    defaultAngle: 110,
    minAngle: 60,
    maxAngle: 145,
    lockoutAngle: 160,
    presets: [
      DepthPreset('Easier', 130, 'A partial squat'),
      DepthPreset('Standard', 110, 'Thighs heading toward level'),
      DepthPreset('Parallel', 90, 'Thighs level with the floor'),
    ],
  );

  /// Null for movements with no depth (plank).
  static DepthStandard? forMovement(String? movement) {
    switch (movement?.toLowerCase()) {
      case 'pushups':
        return pushups;
      case 'squats':
        return squats;
      default:
        return null;
    }
  }

  /// The coach's angle, or the default, clamped to what's allowed.
  int effectiveAngle(int? coachAngle) =>
      (coachAngle ?? defaultAngle).clamp(minAngle, maxAngle);

  /// Short description of an angle for the challenge page.
  String describe(int angle) {
    for (final p in presets) {
      if (p.angle == angle)
        return '${p.label}: ${p.hint.toLowerCase()} ($angle° $joint)';
    }
    return 'Custom: $joint below $angle°';
  }
}

class DepthPreset {
  final String label;
  final int angle;
  final String hint;
  const DepthPreset(this.label, this.angle, this.hint);
}
