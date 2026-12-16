import 'package:flutter_test/flutter_test.dart';
import 'package:victoryreelsapp/services/depth_standard.dart';
import 'package:victoryreelsapp/services/exercise_tracker.dart';

void main() {
  Duration at(double s) => Duration(milliseconds: (s * 1000).round());

  group('rep counting events', () {
    test('a full rep fires reachedDepth then rep, once each', () {
      final t = PushupCounter();
      expect(t.updateAngle(160, at(0)), isNull);
      expect(t.updateAngle(120, at(0.5)), isNull);
      expect(t.updateAngle(90, at(1)), TrackerEvent.reachedDepth);
      // Staying down doesn't fire again.
      expect(t.updateAngle(80, at(1.2)), isNull);
      expect(t.updateAngle(120, at(1.5)), isNull);
      expect(t.updateAngle(160, at(2)), TrackerEvent.rep);
      expect(t.result, 1);
      expect(t.repTimestamps, [2.0]);
    });

    test('coming up without reaching depth is no rep', () {
      final t = PushupCounter();
      t.updateAngle(160, at(0));
      t.updateAngle(100, at(1)); // above the 95° default
      expect(t.updateAngle(160, at(2)), isNull);
      expect(t.result, 0);
    });

    test('a missing joint changes nothing', () {
      final t = PushupCounter();
      t.updateAngle(90, at(1));
      expect(t.updateAngle(null, at(1.5)), isNull);
      expect(t.gauge.angle, isNull);
      expect(t.gauge.isDown, isTrue);
      expect(t.updateAngle(160, at(2)), TrackerEvent.rep);
    });
  });

  group("coach's depth standard", () {
    test('a stricter depth needs a deeper rep', () {
      final t = ExerciseTracker.forChallengeType('Pushups', depthAngle: 80)
          as PushupCounter;
      t.updateAngle(90, at(1)); // would count at the default 95°
      t.updateAngle(160, at(2));
      expect(t.result, 0);
      t.updateAngle(75, at(3));
      t.updateAngle(160, at(4));
      expect(t.result, 1);
    });

    test('no setting means the default', () {
      final t = ExerciseTracker.forChallengeType('Squats') as SquatCounter;
      expect(t.downThreshold, 110);
      expect(t.upThreshold, 160);
    });

    test('out-of-range settings are clamped', () {
      final t = ExerciseTracker.forChallengeType('pushups', depthAngle: 170)
          as PushupCounter;
      expect(t.downThreshold, DepthStandard.pushups.maxAngle);
    });

    test('plank has no gauge', () {
      expect(ExerciseTracker.forChallengeType('Plank')!.gauge, isNull);
    });
  });

  test('gauge reports the live angle and thresholds', () {
    final t = SquatCounter(downThreshold: 90);
    t.updateAngle(100, at(0));
    final g = t.gauge;
    expect(g.angle, 100);
    expect(g.downThreshold, 90);
    expect(g.upThreshold, 160);
    expect(g.isDown, isFalse);
  });
}
