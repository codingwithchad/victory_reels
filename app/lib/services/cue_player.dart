import 'package:audioplayers/audioplayers.dart';

import 'exercise_tracker.dart';

/// Sound cues while recording: a tick when the athlete reaches depth and a
/// chime when a rep counts. A phone on the floor is hard to read mid-rep,
/// so the ear does what the gauge can't. Turned off in Recording settings.
///
/// The camera is recording audio at the same time, so the cues must mix
/// with the microphone instead of taking over the audio session (on iOS a
/// plain "playback" session would interrupt the recording). The cues end up
/// in the video too, which is fine: they're part of the attempt.
class CuePlayer {
  final AudioPlayer _depth = AudioPlayer(playerId: 'cue-depth');
  final AudioPlayer _rep = AudioPlayer(playerId: 'cue-rep');
  bool _ready = false;

  static final AudioContext _mixWithRecording = AudioContext(
    iOS: AudioContextIOS(
      category: AVAudioSessionCategory.playAndRecord,
      options: const {
        AVAudioSessionOptions.mixWithOthers,
        AVAudioSessionOptions.defaultToSpeaker,
      },
    ),
    android: const AudioContextAndroid(
      isSpeakerphoneOn: false,
      stayAwake: false,
      contentType: AndroidContentType.sonification,
      usageType: AndroidUsageType.assistanceSonification,
      // Don't steal audio focus from the recording.
      audioFocus: AndroidAudioFocus.none,
    ),
  );

  Future<void> init() async {
    try {
      for (final player in [_depth, _rep]) {
        await player.setAudioContext(_mixWithRecording);
        // Keep the source loaded after it finishes, so resume() replays it.
        await player.setReleaseMode(ReleaseMode.stop);
      }
      await _depth.setSource(AssetSource('sounds/depth_tick.wav'));
      await _rep.setSource(AssetSource('sounds/rep_chime.wav'));
      _ready = true;
    } catch (_) {
      // Cues are a nice-to-have; never block recording on them.
      _ready = false;
    }
  }

  void play(TrackerEvent event) {
    if (!_ready) return;
    final player = event == TrackerEvent.rep ? _rep : _depth;
    // Restart from the top so quick reps don't swallow a cue.
    player.stop().then((_) => player.resume()).catchError((_) {});
  }

  Future<void> dispose() async {
    await _depth.dispose();
    await _rep.dispose();
  }
}
