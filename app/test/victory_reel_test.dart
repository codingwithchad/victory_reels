import 'package:flutter_test/flutter_test.dart';
import 'package:victoryreelsapp/models/victory_reel.dart';

void main() {
  group('VictoryReel.fromJson', () {
    test('locked reel without a video parses safely', () {
      // The server withholds video/caption/counts for locked reels.
      final reel = VictoryReel.fromJson({
        'id': 1,
        'user': 'someone',
        'video': null,
        'caption': null,
        'is_locked': true,
        'detected_reps': null,
        'claimed_reps': null,
        'rep_timestamps': [],
      });
      expect(reel.isLocked, isTrue);
      expect(reel.videoUrl, isEmpty);
      expect(reel.repTimestamps, isEmpty);
    });

    test('absolute video URLs are kept as-is', () {
      final reel = VictoryReel.fromJson({
        'id': 2,
        'user': 'someone',
        'video': 'https://cdn.example.com/v.mp4',
        'is_locked': false,
        'rep_timestamps': [1, 2.5],
      });
      expect(reel.videoUrl, 'https://cdn.example.com/v.mp4');
      expect(reel.repTimestamps, [1.0, 2.5]);
    });
  });
}
