import 'package:flutter/material.dart';

/// Pre-recording countdown overlay.
///
/// Shows [instruction] (e.g. "get your whole body in frame") above the
/// number during the get-ready phase; the final 3-2-1 renders bigger and
/// green to signal "about to start".
class CountdownTimer extends StatelessWidget {
  final int remainingTime;
  final String? instruction;

  const CountdownTimer({
    super.key,
    required this.remainingTime,
    this.instruction,
  });

  @override
  Widget build(BuildContext context) {
    final isFinal = remainingTime <= 3;
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (instruction != null)
            Container(
              margin: const EdgeInsets.symmetric(horizontal: 24),
              padding:
                  const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
              decoration: BoxDecoration(
                color: Colors.black54,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Text(
                instruction!,
                textAlign: TextAlign.center,
                style: const TextStyle(
                  fontSize: 22,
                  color: Colors.white,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          Text(
            '$remainingTime',
            style: TextStyle(
              fontSize: isFinal ? 120 : 80,
              color: isFinal ? Colors.greenAccent : Colors.white,
              fontWeight: FontWeight.bold,
              shadows: const [
                Shadow(
                  offset: Offset(2, 2),
                  blurRadius: 10,
                  color: Colors.black,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
