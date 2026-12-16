import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:video_player/video_player.dart';

import 'package:victoryreelsapp/constants.dart';
import 'package:victoryreelsapp/services/api_service.dart';

/// A coach's demonstration of a movement, as the API returns it
/// (`challenge.demos[]`): either a video file or a link.
class ChallengeDemo {
  final String movement;

  /// Absolute URL of an uploaded/recorded video, or null for a link.
  final String? videoUrl;

  /// An outside link (e.g. YouTube), or null for a video file.
  final String? link;

  const ChallengeDemo({required this.movement, this.videoUrl, this.link});

  factory ChallengeDemo.fromJson(Map<String, dynamic> json) {
    final video = json['video']?.toString();
    final link = json['video_url']?.toString();
    return ChallengeDemo(
      movement: json['movement'].toString(),
      videoUrl: video == null || video.isEmpty
          ? null
          : video.startsWith('http')
              ? video
              : '$baseUrl$video',
      link: link == null || link.isEmpty ? null : link,
    );
  }

  static List<ChallengeDemo> listFrom(dynamic json) => (json as List? ?? [])
      .map((d) => ChallengeDemo.fromJson(d as Map<String, dynamic>))
      .toList();

  /// The demo for [movement], if the coach has added one.
  static ChallengeDemo? find(List<ChallengeDemo> demos, String? movement) {
    for (final d in demos) {
      if (d.movement == movement) return d;
    }
    return null;
  }

  bool get isLink => link != null;
}

/// Plays the demo: a video file in the app, a link in the browser/YouTube.
Future<void> openDemo(BuildContext context, ChallengeDemo demo) async {
  if (demo.isLink) {
    final uri = Uri.tryParse(demo.link!);
    final opened = uri != null &&
        await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (!opened && context.mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text("Couldn't open ${demo.link}")),
      );
    }
    return;
  }
  await Navigator.push(
    context,
    MaterialPageRoute(builder: (_) => DemoPlayerScreen(demo: demo)),
  );
}

/// Full-screen player for an uploaded demo, looping, tap to pause.
class DemoPlayerScreen extends StatefulWidget {
  final ChallengeDemo demo;
  const DemoPlayerScreen({super.key, required this.demo});

  @override
  State<DemoPlayerScreen> createState() => _DemoPlayerScreenState();
}

class _DemoPlayerScreenState extends State<DemoPlayerScreen> {
  late final VideoPlayerController _controller;
  bool _failed = false;

  @override
  void initState() {
    super.initState();
    _controller =
        VideoPlayerController.networkUrl(Uri.parse(widget.demo.videoUrl!))
          ..setLooping(true);
    _controller.initialize().then((_) {
      if (!mounted) return;
      setState(() {});
      _controller.play();
    }).catchError((_) {
      if (mounted) setState(() => _failed = true);
    });
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      appBar: AppBar(
        backgroundColor: Colors.black,
        foregroundColor: Colors.white,
        title: Text('${widget.demo.movement} demo'),
      ),
      body: Center(
        child: _failed
            ? const Text("This demo video couldn't be played.",
                style: TextStyle(color: Colors.white70))
            : !_controller.value.isInitialized
                ? const CircularProgressIndicator()
                : GestureDetector(
                    onTap: () => setState(() => _controller.value.isPlaying
                        ? _controller.pause()
                        : _controller.play()),
                    child: AspectRatio(
                      aspectRatio: _controller.value.aspectRatio,
                      child: Stack(
                        alignment: Alignment.center,
                        children: [
                          VideoPlayer(_controller),
                          if (!_controller.value.isPlaying)
                            const Icon(Icons.play_circle_fill,
                                size: 80, color: Colors.white70),
                          Align(
                            alignment: Alignment.bottomCenter,
                            child: VideoProgressIndicator(_controller,
                                allowScrubbing: true),
                          ),
                        ],
                      ),
                    ),
                  ),
      ),
    );
  }
}

/// "Watch the demo" button. Hidden when there's no demo.
class WatchDemoButton extends StatelessWidget {
  final ChallengeDemo? demo;
  final bool dark;
  const WatchDemoButton({super.key, required this.demo, this.dark = false});

  @override
  Widget build(BuildContext context) {
    if (demo == null) return const SizedBox.shrink();
    return OutlinedButton.icon(
      key: const ValueKey('watch-demo'),
      style: OutlinedButton.styleFrom(
        foregroundColor: dark ? Colors.white : Colors.deepPurple,
        side: BorderSide(color: dark ? Colors.white54 : Colors.deepPurple),
        minimumSize: const Size.fromHeight(44),
      ),
      icon: Icon(demo!.isLink ? Icons.open_in_new : Icons.play_circle_outline),
      label: Text('Watch the ${demo!.movement.toLowerCase()} demo'),
      onPressed: () => openDemo(context, demo!),
    );
  }
}

/// What the coach picked for a demo, before it's sent to the server.
class DemoChoice {
  final String? filePath;
  final String? link;
  const DemoChoice.file(String path)
      : filePath = path,
        link = null;
  const DemoChoice.link(String url)
      : link = url,
        filePath = null;

  String get summary => link ?? 'Video from your phone';

  /// Send it to the server as the challenge's demo for [movement].
  Future<ChallengeDemo> save(String challengeId, String movement) async {
    final json = filePath != null
        ? await ApiService.setDemoVideo(challengeId, movement, filePath!)
        : await ApiService.setDemoLink(challengeId, movement, link!);
    return ChallengeDemo.fromJson(json);
  }
}

enum _DemoSource { record, upload, link, remove }

/// Lets the coach record, upload, or link a demo. Returns null if they
/// backed out; [removeRequested] is called if they chose to remove one.
Future<DemoChoice?> pickDemo(
  BuildContext context, {
  required String movement,
  bool canRemove = false,
  VoidCallback? removeRequested,
}) async {
  final source = await showModalBottomSheet<_DemoSource>(
    context: context,
    builder: (ctx) => SafeArea(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          ListTile(
            title: Text('$movement demo',
                style: const TextStyle(fontWeight: FontWeight.bold)),
            subtitle: const Text(
                'Show the form you expect. Athletes can watch it every day '
                'before they record.'),
          ),
          ListTile(
            leading: const Icon(Icons.videocam),
            title: const Text('Record a demo'),
            onTap: () => Navigator.pop(ctx, _DemoSource.record),
          ),
          ListTile(
            leading: const Icon(Icons.video_library),
            title: const Text('Upload a video'),
            onTap: () => Navigator.pop(ctx, _DemoSource.upload),
          ),
          ListTile(
            leading: const Icon(Icons.link),
            title: const Text('Link a video (e.g. YouTube)'),
            onTap: () => Navigator.pop(ctx, _DemoSource.link),
          ),
          if (canRemove)
            ListTile(
              leading: const Icon(Icons.delete_outline, color: Colors.red),
              title: const Text('Remove the demo',
                  style: TextStyle(color: Colors.red)),
              onTap: () => Navigator.pop(ctx, _DemoSource.remove),
            ),
        ],
      ),
    ),
  );
  if (source == null || !context.mounted) return null;

  switch (source) {
    case _DemoSource.record:
    case _DemoSource.upload:
      final file = await ImagePicker().pickVideo(
        source: source == _DemoSource.record
            ? ImageSource.camera
            : ImageSource.gallery,
        maxDuration: const Duration(minutes: 3),
      );
      return file == null ? null : DemoChoice.file(file.path);
    case _DemoSource.link:
      final link = await _askForLink(context);
      return link == null ? null : DemoChoice.link(link);
    case _DemoSource.remove:
      removeRequested?.call();
      return null;
  }
}

/// A link the server will accept: http(s) with a host.
bool isValidDemoLink(String text) {
  final uri = Uri.tryParse(text.trim());
  return uri != null &&
      (uri.scheme == 'http' || uri.scheme == 'https') &&
      uri.host.isNotEmpty;
}

Future<String?> _askForLink(BuildContext context) {
  final controller = TextEditingController();
  return showDialog<String>(
    context: context,
    builder: (ctx) => StatefulBuilder(
      builder: (ctx, setState) {
        final valid = isValidDemoLink(controller.text);
        return AlertDialog(
          title: const Text('Link a demo video'),
          content: TextField(
            controller: controller,
            autofocus: true,
            keyboardType: TextInputType.url,
            decoration: const InputDecoration(hintText: 'https://youtu.be/...'),
            onChanged: (_) => setState(() {}),
          ),
          actions: [
            TextButton(
                onPressed: () => Navigator.pop(ctx),
                child: const Text('Cancel')),
            TextButton(
              onPressed: valid
                  ? () => Navigator.pop(ctx, controller.text.trim())
                  : null,
              child: const Text('Save'),
            ),
          ],
        );
      },
    ),
  );
}
