import 'package:flutter/material.dart';
import 'package:video_player/video_player.dart';

class VictoryReelPlayer extends StatefulWidget {
  final String videoUrl;
  final String caption;
  final String username;

  const VictoryReelPlayer({
    super.key,
    required this.videoUrl,
    required this.caption,
    required this.username,
  });

  @override
  State<VictoryReelPlayer> createState() => _VictoryReelPlayerState();
}

class _VictoryReelPlayerState extends State<VictoryReelPlayer> {
  late VideoPlayerController _controller;

  @override
  void initState() {
    super.initState();
    _controller = VideoPlayerController.network(widget.videoUrl)
      ..initialize().then((_) {
        setState(() {});
        _controller.play();
        _controller.setLooping(true);
      });
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        if (_controller.value.isInitialized)
          SizedBox.expand(
            child: FittedBox(
              fit: BoxFit.cover,
              child: SizedBox(
                width: _controller.value.size.width,
                height: _controller.value.size.height,
                child: VideoPlayer(_controller),
              ),
            ),
          )
        else
          const Center(child: CircularProgressIndicator()),

        // Caption overlay
        Positioned(
          left: 16,
          bottom: 40,
          right: 16,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('@${widget.username}',
                  style: const TextStyle(
                      color: Colors.white, fontWeight: FontWeight.bold)),
              const SizedBox(height: 4),
              Text(widget.caption, style: const TextStyle(color: Colors.white)),
            ],
          ),
        ),
      ],
    );
  }
}
