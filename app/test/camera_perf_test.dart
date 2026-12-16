import 'package:flutter_test/flutter_test.dart';
import 'package:victoryreelsapp/services/camera_perf.dart';

Duration ms(int n) => Duration(milliseconds: n);

void main() {
  CameraPerfMeter meter() => CameraPerfMeter(
      camera: '1', cameras: '2: 0 (back), 1 (front)', platform: 'android');

  test('30 fps camera with detection on every third frame', () {
    final m = meter();
    for (var i = 0; i < 90; i++) {
      final at = ms(i * 33);
      m.frameArrived(at, width: 1280, height: 720, format: 'nv21');
      if (i % 3 == 0) {
        m.detected(at + ms(50), ms(50), foundPose: true);
      } else {
        m.frameDropped();
      }
    }
    expect(m.frames, 90);
    expect(m.dropped, 60);
    expect(m.liveFrameRate, closeTo(30.3, 0.5));
    expect(m.liveDetectionRate, closeTo(10.1, 0.5));
    expect(m.averageDetectMs, 50);
    expect(m.longestGap, ms(33));
    expect(m.resolution, '1280x720');

    final s = m.summary();
    expect(s.frameRate, closeTo(30.3, 0.5));
    expect(s.dropPercent, closeTo(66.7, 0.1));
    expect(s.text, contains('Poses detected: 30'));
  });

  test('p95 picks out the slow detections', () {
    final m = meter();
    for (var i = 0; i < 100; i++) {
      m.frameArrived(ms(i * 100));
      m.detected(ms(i * 100 + 40), ms(i < 90 ? 40 : 300), foundPose: i.isEven);
    }
    expect(m.p95DetectMs, 300);
    expect(m.withPose, 50);
  });

  test('a stall shows up as the longest gap', () {
    final m = meter();
    m.frameArrived(ms(0));
    m.frameArrived(ms(33));
    m.frameArrived(ms(533));
    expect(m.longestGap, ms(500));
  });

  test('summary survives a round trip through storage', () {
    final m = meter()
      ..frameArrived(ms(0))
      ..detected(ms(40), ms(40), foundPose: true);
    final s = m.summary();
    final back = CameraPerfSummary.fromJson(s.toJson());
    expect(back.text, s.text);
  });

  test('an empty recording reports zeros, not errors', () {
    final s = meter().summary();
    expect(s.frameRate, 0);
    expect(s.dropPercent, 0);
    expect(s.p95DetectMs, 0);
  });
}
