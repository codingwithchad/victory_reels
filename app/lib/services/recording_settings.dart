import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import 'package:victoryreelsapp/services/camera_perf.dart';

/// The athlete's recording preferences, kept on the device.
class RecordingSettings {
  static const _soundCuesKey = 'recording.sound_cues';
  static const _depthGaugeKey = 'recording.depth_gauge';
  static const _perfReadoutKey = 'recording.perf_readout';
  static const _lastPerfKey = 'recording.last_perf';

  /// Play a tick at depth and a chime on each counted rep.
  final bool soundCues;

  /// Show the live up/down depth gauge while recording.
  final bool depthGauge;

  /// Developer: show camera and pose-detection speed while recording.
  final bool perfReadout;

  const RecordingSettings({
    this.soundCues = true,
    this.depthGauge = true,
    this.perfReadout = false,
  });

  RecordingSettings copyWith(
          {bool? soundCues, bool? depthGauge, bool? perfReadout}) =>
      RecordingSettings(
        soundCues: soundCues ?? this.soundCues,
        depthGauge: depthGauge ?? this.depthGauge,
        perfReadout: perfReadout ?? this.perfReadout,
      );

  static Future<RecordingSettings> load() async {
    final prefs = await SharedPreferences.getInstance();
    return RecordingSettings(
      soundCues: prefs.getBool(_soundCuesKey) ?? true,
      depthGauge: prefs.getBool(_depthGaugeKey) ?? true,
      perfReadout: prefs.getBool(_perfReadoutKey) ?? false,
    );
  }

  static Future<void> setSoundCues(bool on) async =>
      (await SharedPreferences.getInstance()).setBool(_soundCuesKey, on);

  static Future<void> setDepthGauge(bool on) async =>
      (await SharedPreferences.getInstance()).setBool(_depthGaugeKey, on);

  static Future<void> setPerfReadout(bool on) async =>
      (await SharedPreferences.getInstance()).setBool(_perfReadoutKey, on);

  /// The numbers from the last recording made with the readout on.
  static Future<CameraPerfSummary?> lastPerf() async {
    final raw = (await SharedPreferences.getInstance()).getString(_lastPerfKey);
    if (raw == null) return null;
    try {
      return CameraPerfSummary.fromJson(jsonDecode(raw));
    } catch (_) {
      return null;
    }
  }

  static Future<void> saveLastPerf(CameraPerfSummary summary) async =>
      (await SharedPreferences.getInstance())
          .setString(_lastPerfKey, jsonEncode(summary.toJson()));
}
