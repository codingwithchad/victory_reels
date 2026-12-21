// Every attempt needs a score: reps, or seconds held for plank.
import 'package:flutter_test/flutter_test.dart';
import 'package:victoryreelsapp/screens/challenges/victory_reel_trim_screen.dart';

void main() {
  test('reps: a number is required', () {
    expect(reelCountProblem('', isPlank: false, recordingSeconds: 60),
        contains('reps'));
    expect(reelCountProblem(' 23 ', isPlank: false, recordingSeconds: 60),
        isNull);
  });

  test('reps are not limited by the recording length', () {
    expect(
        reelCountProblem('75', isPlank: false, recordingSeconds: 60), isNull);
  });

  test('plank: seconds are required and cannot exceed the recording', () {
    expect(reelCountProblem('', isPlank: true, recordingSeconds: 120),
        contains('seconds'));
    expect(
        reelCountProblem('120', isPlank: true, recordingSeconds: 120), isNull);
    expect(reelCountProblem('121', isPlank: true, recordingSeconds: 120),
        contains('at most 120'));
  });
}
