import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:victoryreelsapp/constants.dart';
import 'package:victoryreelsapp/models/victory_reel.dart';
import 'package:victoryreelsapp/models/coach.dart';
import 'package:victoryreelsapp/screens/coach/coach_review_screen.dart';
import 'package:victoryreelsapp/screens/settings/recording_settings_screen.dart';
import 'package:victoryreelsapp/services/depth_standard.dart';
import 'package:victoryreelsapp/services/exercise_tracker.dart';
import 'package:victoryreelsapp/services/recording_settings.dart';
import 'package:victoryreelsapp/widgets/challenge/demo_video.dart';
import 'package:victoryreelsapp/widgets/victory_reel_recording/depth_gauge.dart';

void main() {
  group('DepthStandard', () {
    test('matches the server defaults and ranges', () {
      // backend/api/models/challenge.py: DEFAULT_DEPTH_ANGLES etc.
      expect(DepthStandard.pushups.defaultAngle, 95);
      expect(DepthStandard.squats.defaultAngle, 110);
      expect([DepthStandard.pushups.minAngle, DepthStandard.pushups.maxAngle],
          [60, 140]);
      expect([DepthStandard.squats.minAngle, DepthStandard.squats.maxAngle],
          [60, 145]);
      expect(DepthStandard.forMovement('Plank'), isNull);
    });

    test('every preset is in range and below lockout', () {
      for (final std in [DepthStandard.pushups, DepthStandard.squats]) {
        for (final p in std.presets) {
          expect(p.angle, inInclusiveRange(std.minAngle, std.maxAngle));
          expect(p.angle, lessThan(std.lockoutAngle));
        }
      }
    });

    test('describes presets by name and other angles as custom', () {
      expect(DepthStandard.pushups.describe(80), startsWith('Strict'));
      expect(DepthStandard.pushups.describe(85), 'Custom: elbow below 85°');
    });
  });

  group('VictoryReel review fields', () {
    test('parses the coach ruling', () {
      final reel = VictoryReel.fromJson({
        'id': 'r1',
        'user': 'a',
        'video': 'https://cdn.example.com/v.mp4',
        'is_locked': false,
        'claimed_reps': 12,
        'detected_reps': 8,
        'verified_reps': 10,
        'review_note': 'two were short',
      });
      expect(reel.isReviewed, isTrue);
      expect(reel.standingCount, 10);
      expect(reel.countsDisagree, isTrue);
      expect(reel.reviewNote, 'two were short');
    });

    test('an empty note is no note; no claim is no disagreement', () {
      final reel = VictoryReel.fromJson({
        'id': 'r2',
        'user': 'a',
        'video': null,
        'is_locked': false,
        'detected_reps': 8,
        'review_note': '',
      });
      expect(reel.reviewNote, isNull);
      expect(reel.isReviewed, isFalse);
      expect(reel.countsDisagree, isFalse);
      expect(reel.standingCount, 8);
    });
  });

  group('ChallengeDemo', () {
    test('a relative video path becomes an absolute URL', () {
      final demo = ChallengeDemo.fromJson({
        'movement': 'Pushups',
        'video': '/media/demo_videos/d.mp4',
        'video_url': '',
      });
      expect(demo.videoUrl, '$baseUrl/media/demo_videos/d.mp4');
      expect(demo.isLink, isFalse);
    });

    test('a link demo', () {
      final demo = ChallengeDemo.fromJson({
        'movement': 'Squats',
        'video': null,
        'video_url': 'https://youtu.be/x'
      });
      expect(demo.isLink, isTrue);
      expect(demo.videoUrl, isNull);
    });

    test('find picks the demo for the movement', () {
      final demos = ChallengeDemo.listFrom([
        {'movement': 'Pushups', 'video_url': 'https://a.example'},
      ]);
      expect(ChallengeDemo.find(demos, 'Pushups'), isNotNull);
      expect(ChallengeDemo.find(demos, 'Squats'), isNull);
    });

    test('only web links are accepted', () {
      expect(isValidDemoLink('https://youtu.be/abc'), isTrue);
      expect(isValidDemoLink(' http://example.com/x '), isTrue);
      expect(isValidDemoLink('javascript:alert(1)'), isFalse);
      expect(isValidDemoLink('youtu.be/abc'), isFalse);
      expect(isValidDemoLink(''), isFalse);
    });
  });

  test('CoachAccess: only coaches and admins get the coach section', () {
    final member = CoachAccess.fromJson({
      'user_id': 7,
      'has_coach_access': false,
      'can_create_gym': true,
      'gyms': [
        {'id': 'g1', 'name': 'Box', 'role': 'member'},
      ],
    });
    expect(member.hasCoachAccess, isFalse);
    expect(member.staffGyms, isEmpty);

    final coach = CoachAccess.fromJson({
      'user_id': 8,
      'has_coach_access': true,
      'gyms': [
        {'id': 'g1', 'name': 'Box', 'role': 'coach'},
        {'id': 'g2', 'name': 'Other', 'role': 'member'},
        {'id': 'g3', 'name': 'Mine', 'role': 'admin'},
      ],
    });
    expect(coach.userId, 8);
    expect(coach.staffGyms.map((g) => g.id), ['g1', 'g3']);
    expect(coach.staffGyms.last.isAdmin, isTrue);
  });

  test('StaffMember roles', () {
    final m = StaffMember.fromJson(
        {'id': 3, 'username': 'casey', 'role': 'coach', 'is_owner': false});
    expect(m.isStaff, isTrue);
    expect(StaffMember.roleLabel('admin'), 'Admin');
    expect(StaffMember.roleLabel('member'), 'Member');
  });

  test('ReviewItem parses reasons', () {
    final item = ReviewItem.fromJson({
      'id': 'r1',
      'user': 'a',
      'video': null,
      'is_locked': false,
      'review_reasons': ['mismatch', 'top'],
      'needs_review': true,
      'challenge_title': 'Plank week',
      'challenge_type': 'Plank',
      'reviewed_by': null,
      'created_at': '2026-12-15T10:00:00Z',
    });
    expect(item.reasons.map(ReviewItem.reasonLabel),
        ['Counts differ', 'Top score']);
    expect(item.needsReview, isTrue);
    expect(item.challengeTitle, 'Plank week');
    expect(item.unit, 'seconds');
    expect(item.reviewedBy, isNull);
    expect(item.createdAt, DateTime.utc(2026, 12, 15, 10));
  });

  group('DepthGauge', () {
    Widget gauge(GaugeReading r) => MaterialApp(
          home: Scaffold(
              body: Center(
                  child: SizedBox(height: 300, child: DepthGauge(reading: r)))),
        );

    testWidgets('shows DOWN while below depth', (tester) async {
      await tester.pumpWidget(gauge(const GaugeReading(
          angle: 80, downThreshold: 95, upThreshold: 155, isDown: true)));
      final state =
          tester.widget<Text>(find.byKey(const ValueKey('depth-gauge-state')));
      expect(state.data, 'DOWN');
    });

    testWidgets('shows a dash when the joint is not visible', (tester) async {
      await tester.pumpWidget(gauge(const GaugeReading(
          angle: null, downThreshold: 95, upThreshold: 155, isDown: false)));
      final state =
          tester.widget<Text>(find.byKey(const ValueKey('depth-gauge-state')));
      expect(state.data, '—');
    });
  });

  group('Recording settings', () {
    test('both default to on', () async {
      SharedPreferences.setMockInitialValues({});
      final s = await RecordingSettings.load();
      expect(s.soundCues, isTrue);
      expect(s.depthGauge, isTrue);
    });

    testWidgets('turning sound cues off is remembered', (tester) async {
      SharedPreferences.setMockInitialValues({});
      await tester
          .pumpWidget(const MaterialApp(home: RecordingSettingsScreen()));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('setting-sound-cues')));
      await tester.pumpAndSettle();
      final s = await RecordingSettings.load();
      expect(s.soundCues, isFalse);
      expect(s.depthGauge, isTrue);
    });
  });
}
