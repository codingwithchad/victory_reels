import 'package:flutter/material.dart';

import 'package:victoryreelsapp/services/recording_settings.dart';

/// Recording preferences: the live depth gauge and the sound cues.
class RecordingSettingsScreen extends StatefulWidget {
  const RecordingSettingsScreen({super.key});

  @override
  State<RecordingSettingsScreen> createState() =>
      _RecordingSettingsScreenState();
}

class _RecordingSettingsScreenState extends State<RecordingSettingsScreen> {
  RecordingSettings? _settings;

  @override
  void initState() {
    super.initState();
    RecordingSettings.load().then((s) {
      if (mounted) setState(() => _settings = s);
    });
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
                    setState(() => _settings = RecordingSettings(
                        soundCues: s.soundCues, depthGauge: on));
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
                    setState(() => _settings = RecordingSettings(
                        soundCues: on, depthGauge: s.depthGauge));
                  },
                ),
              ],
            ),
    );
  }
}
