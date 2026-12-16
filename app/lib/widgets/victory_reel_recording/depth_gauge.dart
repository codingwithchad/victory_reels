import 'package:flutter/material.dart';

import 'package:victoryreelsapp/services/exercise_tracker.dart';

/// The live up/down depth gauge drawn beside the camera while recording,
/// styled like the talk's slide clips: a vertical bar on a 60–180° scale,
/// green above the lockout angle ("up"), orange below the depth angle
/// ("down"), and a white arrow at the athlete's current joint angle.
class DepthGauge extends StatelessWidget {
  final GaugeReading reading;
  final double width;

  const DepthGauge({super.key, required this.reading, this.width = 72});

  static const upColor = Color(0xFF6FA878);
  static const downColor = Color(0xFFF26B1D);
  static const midColor = Color(0xFF4A5160);

  @override
  Widget build(BuildContext context) {
    final state = reading.isDown ? 'DOWN' : 'UP';
    return Container(
      width: width,
      padding: const EdgeInsets.symmetric(vertical: 8),
      decoration: BoxDecoration(
        color: const Color(0xE61C1F26),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        children: [
          const Text('UP',
              style: TextStyle(
                  color: Colors.white,
                  fontWeight: FontWeight.bold,
                  fontSize: 13)),
          const SizedBox(height: 6),
          Expanded(
            child: CustomPaint(
              key: const ValueKey('depth-gauge-bar'),
              painter: _GaugePainter(reading),
              size: Size.infinite,
            ),
          ),
          const SizedBox(height: 6),
          Text('DOWN',
              style: TextStyle(
                  color: downColor.withValues(alpha: 0.9),
                  fontWeight: FontWeight.bold,
                  fontSize: 11)),
          const SizedBox(height: 2),
          Text(
            reading.angle == null ? '—' : state,
            key: const ValueKey('depth-gauge-state'),
            style: TextStyle(
              color: reading.isDown ? downColor : upColor,
              fontWeight: FontWeight.w900,
              fontSize: 16,
            ),
          ),
        ],
      ),
    );
  }
}

class _GaugePainter extends CustomPainter {
  final GaugeReading reading;
  _GaugePainter(this.reading);

  /// y for an angle: the scale's top (180°) at 0, bottom (60°) at height.
  double _y(double deg, double height) {
    final clamped =
        deg.clamp(GaugeReading.scaleMin, GaugeReading.scaleMax).toDouble();
    final t = (clamped - GaugeReading.scaleMin) /
        (GaugeReading.scaleMax - GaugeReading.scaleMin);
    return height * (1 - t);
  }

  @override
  void paint(Canvas canvas, Size size) {
    const barWidth = 14.0;
    final barLeft = size.width * 0.55 - barWidth / 2;
    final h = size.height;
    final upY = _y(reading.upThreshold, h);
    final downY = _y(reading.downThreshold, h);

    final paint = Paint();
    paint.color = DepthGauge.upColor;
    canvas.drawRect(Rect.fromLTRB(barLeft, 0, barLeft + barWidth, upY), paint);
    paint.color = DepthGauge.midColor;
    canvas.drawRect(
        Rect.fromLTRB(barLeft, upY, barLeft + barWidth, downY), paint);
    paint.color = DepthGauge.downColor;
    canvas.drawRect(
        Rect.fromLTRB(barLeft, downY, barLeft + barWidth, h), paint);

    // Threshold numbers to the left of the bar.
    for (final deg in [reading.upThreshold, reading.downThreshold]) {
      final tp = TextPainter(
        text: TextSpan(
          text: deg.round().toString(),
          style: const TextStyle(color: Colors.white, fontSize: 11),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      tp.paint(
          canvas, Offset(barLeft - tp.width - 4, _y(deg, h) - tp.height / 2));
    }

    // Arrow at the current angle, pointing at the bar from the right.
    final angle = reading.angle;
    if (angle != null) {
      final y = _y(angle, h);
      final tip = barLeft + barWidth + 3;
      final path = Path()
        ..moveTo(tip, y)
        ..lineTo(tip + 14, y - 9)
        ..lineTo(tip + 14, y + 9)
        ..close();
      canvas.drawPath(path, Paint()..color = Colors.white);
    }
  }

  @override
  bool shouldRepaint(_GaugePainter old) =>
      old.reading.angle != reading.angle ||
      old.reading.isDown != reading.isDown ||
      old.reading.downThreshold != reading.downThreshold;
}
