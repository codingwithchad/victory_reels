import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'package:victoryreelsapp/services/camera_perf.dart';
import 'package:victoryreelsapp/services/recording_settings.dart';

/// Recording preferences: the live depth gauge, the sound cues, and a
/// developer readout of camera speed.
class RecordingSettingsScreen extends StatefulWidget {
  const RecordingSettingsScreen({super.key});

  @override
  State<RecordingSettingsScreen> createState() =>
      _RecordingSettingsScreenState();
}

class _RecordingSettingsScreenState extends State<RecordingSettingsScreen> {
  RecordingSettings? _settings;
  CameraPerfSummary? _lastPerf;

  @override
  void initState() {
    super.initState();
    RecordingSettings.load().then((s) {
      if (mounted) setState(() => _settings = s);
    });
    RecordingSettings.lastPerf().then((p) {
      if (mounted) setState(() => _lastPerf = p);
    });
  }

  Future<void> _copyPerf(CameraPerfSummary perf) async {
    await Clipboard.setData(ClipboardData(text: perf.text));
    if (!mounted) return;
    ScaffoldMessenger.of(context)
        .showSnackBar(const SnackBar(content: Text('Copied')));
  }

  @override
  Widget build(BuildContext context) {
    final s = _settings;
    return Scaffold(
      appBar: AppBar(title: const Text('Recording')),
      body: s == null
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              children: [
                SwitchListTile(
                  key: const ValueKey('setting-depth-gauge'),
                  secondary: const Icon(Icons.straighten),
                  title: const Text('Depth gauge'),
                  subtitle: const Text(
                      'Shows how low you are on each rep while you record '
                      '(pushups and squats).'),
                  value: s.depthGauge,
                  onChanged: (on) async {
                    await RecordingSettings.setDepthGauge(on);
                    setState(() => _settings = s.copyWith(depthGauge: on));
                  },
                ),
                const Divider(height: 1),
                SwitchListTile(
                  key: const ValueKey('setting-sound-cues'),
                  secondary: const Icon(Icons.volume_up_outlined),
                  title: const Text('Sound cues'),
                  subtitle: const Text(
                      'A tick when you reach depth and a chime when a rep '
                      'counts, so you can keep your eyes off the phone. The '
                      'sounds are recorded in your video too.'),
                  value: s.soundCues,
                  onChanged: (on) async {
                    await RecordingSettings.setSoundCues(on);
                    setState(() => _settings = s.copyWith(soundCues: on));
                  },
                ),
                const Divider(height: 1),
                const Padding(
                  padding: EdgeInsets.fromLTRB(16, 20, 16, 4),
                  child: Text('Developer',
                      style: TextStyle(fontWeight: FontWeight.bold)),
                ),
                SwitchListTile(
                  key: const ValueKey('setting-perf-readout'),
                  secondary: const Icon(Icons.speed),
                  title: const Text('Performance readout'),
                  subtitle: const Text(
                      'Shows camera frames, poses detected per second and '
                      'detection time while you record. The last '
                      "recording's numbers appear below."),
                  value: s.perfReadout,
                  onChanged: (on) async {
                    await RecordingSettings.setPerfReadout(on);
                    setState(() => _settings = s.copyWith(perfReadout: on));
                  },
                ),
                if (_lastPerf != null)
                  Card(
                    margin: const EdgeInsets.all(16),
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          SelectableText(
                            _lastPerf!.text,
                            style: const TextStyle(
                                fontFamily: 'monospace', fontSize: 12),
                          ),
                          Align(
                            alignment: Alignment.centerRight,
                            child: TextButton.icon(
                              onPressed: () => _copyPerf(_lastPerf!),
                              icon: const Icon(Icons.copy, size: 18),
                              label: const Text('Copy'),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
    );
  }
}
