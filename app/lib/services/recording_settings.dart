import 'package:shared_preferences/shared_preferences.dart';

/// The athlete's recording preferences, kept on the device.
class RecordingSettings {
  static const _soundCuesKey = 'recording.sound_cues';
  static const _depthGaugeKey = 'recording.depth_gauge';

  /// Play a tick at depth and a chime on each counted rep.
  final bool soundCues;

  /// Show the live up/down depth gauge while recording.
  final bool depthGauge;

  const RecordingSettings({this.soundCues = true, this.depthGauge = true});

  static Future<RecordingSettings> load() async {
    final prefs = await SharedPreferences.getInstance();
    return RecordingSettings(
      soundCues: prefs.getBool(_soundCuesKey) ?? true,
      depthGauge: prefs.getBool(_depthGaugeKey) ?? true,
    );
  }

  static Future<void> setSoundCues(bool on) async =>
      (await SharedPreferences.getInstance()).setBool(_soundCuesKey, on);

  static Future<void> setDepthGauge(bool on) async =>
      (await SharedPreferences.getInstance()).setBool(_depthGaugeKey, on);
}
