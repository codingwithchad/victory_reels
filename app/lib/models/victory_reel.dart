import '../constants.dart';

class VictoryReel {
  /// UUID. The same id as the upload that became this reel.
  final String id;
  final String user;
  final String videoUrl;
  final String? caption;
  final bool isLocked;

  /// On-device auto count (reps, or plank hold seconds). Null when the
  /// exercise had no tracker.
  final int? detectedReps;

  /// The athlete's own count, entered before upload. May differ from
  /// [detectedReps] — judges compare both against the video.
  final int? claimedReps;

  /// Second (since recording start) each rep completed — powers the
  /// animated count that ticks up during playback. Empty when unavailable.
  final List<double> repTimestamps;

  /// The coach's ruling after watching the video: the count that stands.
  /// Null until reviewed.
  final int? verifiedReps;
  final String? reviewNote;

  VictoryReel({
    required this.id,
    required this.user,
    required this.videoUrl,
    required this.isLocked,
    this.caption,
    this.detectedReps,
    this.claimedReps,
    this.repTimestamps = const [],
    this.verifiedReps,
    this.reviewNote,
  });

  bool get isReviewed => verifiedReps != null;

  /// The count that stands: the coach's ruling, else the athlete's claim,
  /// else the auto count.
  int? get standingCount => verifiedReps ?? claimedReps ?? detectedReps;

  /// The athlete's count and the auto count disagree (what the coach
  /// reviews). Mirrors VictoryReel.counts_disagree on the server.
  bool get countsDisagree => claimedReps != null && claimedReps != detectedReps;

  factory VictoryReel.fromJson(Map<String, dynamic> json) => VictoryReel(
        id: json['id'].toString(),
        user: json['user'],
        // Locked reels arrive without a video (the server withholds it).
        videoUrl: json['video'] == null
            ? ''
            : json['video'].toString().startsWith('http')
                ? json['video']
                : '$baseUrl${json['video']}',
        caption: json['caption'],
        isLocked: json['is_locked'] ?? false,
        detectedReps: json['detected_reps'],
        claimedReps: json['claimed_reps'],
        repTimestamps: (json['rep_timestamps'] as List?)
                ?.map((v) => (v as num).toDouble())
                .toList() ??
            const [],
        verifiedReps: json['verified_reps'],
        reviewNote: (json['review_note'] as String?)?.isEmpty == true
            ? null
            : json['review_note'],
      );
}
