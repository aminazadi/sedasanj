import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../../app/theme.dart';
import '../../../core/utils/format.dart';

/// One coach mark of the recording-page tour: the widget to spotlight and the
/// copy shown next to it.
class RecordingTourStep {
  const RecordingTourStep({
    required this.target,
    required this.icon,
    required this.title,
    required this.body,
    this.spotInset = 0,
  });

  final GlobalKey target;
  final IconData icon;
  final String title;
  final String body;
  final double spotInset;
}

/// A small, page-local tour overlay. It dims the page, cuts a hole around the
/// current target and shows a card with the explanation just above or below
/// it. Unlike the app-wide onboarding tour it never navigates away, so it can
/// run while a meeting is being recorded.
class RecordingTourOverlay extends StatefulWidget {
  const RecordingTourOverlay({
    super.key,
    required this.hostKey,
    required this.steps,
    required this.onDone,
  });

  /// The box the overlay fills; target rects are converted into this space.
  final GlobalKey hostKey;

  final List<RecordingTourStep> steps;
  final VoidCallback onDone;

  @override
  State<RecordingTourOverlay> createState() => _RecordingTourOverlayState();
}

class _RecordingTourOverlayState extends State<RecordingTourOverlay> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    if (widget.steps.isEmpty) return const SizedBox.shrink();
    final step = widget.steps[_index.clamp(0, widget.steps.length - 1)];
    final colors = SsColors.of(context);
    return LayoutBuilder(
      builder: (context, box) {
        final size = Size(box.maxWidth, box.maxHeight);
        final root =
            widget.hostKey.currentContext?.findRenderObject() as RenderBox?;
        final target =
            step.target.currentContext?.findRenderObject() as RenderBox?;
        var spot = Rect.fromCenter(
          center: Offset(size.width / 2, size.height * 0.38),
          width: 96,
          height: 96,
        );
        if (root != null && target != null && target.hasSize) {
          spot = Rect.fromPoints(
            root.globalToLocal(target.localToGlobal(Offset.zero)),
            root.globalToLocal(
              target.localToGlobal(target.size.bottomRight(Offset.zero)),
            ),
          ).inflate(6 - step.spotInset);
        }
        // Keep the card on screen: below the spotlight when there is room,
        // otherwise above it.
        const cardHeight = 208.0;
        final below = spot.bottom + 14;
        final cardTop = below + cardHeight < size.height
            ? below
            : math.max(12.0, spot.top - cardHeight - 14);
        final stepNumber = toPersianDigits('${_index + 1}');
        final total = toPersianDigits('${widget.steps.length}');
        final last = _index >= widget.steps.length - 1;
        final theme = Theme.of(context);

        return SizedBox.expand(
          child: Stack(
            children: [
              Positioned.fill(
                child: GestureDetector(
                  behavior: HitTestBehavior.opaque,
                  onTap: () {},
                  child: CustomPaint(
                    painter: _TourVeilPainter(
                      spot: spot,
                      veil: colors.ink.withValues(alpha: 0.52),
                      outline: colors.primary,
                    ),
                  ),
                ),
              ),
              Positioned(
                left: 16,
                right: 16,
                top: cardTop,
                child: Semantics(
                  liveRegion: true,
                  child: Material(
                    color: colors.canvas,
                    elevation: 10,
                    shadowColor: colors.ink.withValues(alpha: 0.28),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(20),
                      side: BorderSide(
                        color: colors.primary.withValues(alpha: 0.42),
                      ),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.fromLTRB(18, 16, 18, 10),
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          Row(
                            children: [
                              Container(
                                width: 34,
                                height: 34,
                                decoration: BoxDecoration(
                                  color: colors.selected,
                                  borderRadius: BorderRadius.circular(11),
                                ),
                                child: Icon(
                                  step.icon,
                                  size: 19,
                                  color: colors.primary,
                                ),
                              ),
                              const SizedBox(width: 10),
                              Expanded(
                                child: Text(
                                  step.title,
                                  style: theme.textTheme.titleMedium?.copyWith(
                                    fontWeight: FontWeight.w700,
                                  ),
                                ),
                              ),
                              Text(
                                '$stepNumber از $total',
                                style: theme.textTheme.labelMedium?.copyWith(
                                  color: colors.neutral,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 10),
                          Text(
                            step.body,
                            style: theme.textTheme.bodyMedium?.copyWith(
                              height: 1.75,
                              color: colors.ink,
                            ),
                          ),
                          const SizedBox(height: 6),
                          Row(
                            children: [
                              TextButton(
                                onPressed: widget.onDone,
                                child: const Text('رد کردن'),
                              ),
                              const Spacer(),
                              FilledButton(
                                onPressed: () {
                                  if (last) {
                                    widget.onDone();
                                  } else {
                                    setState(() => _index++);
                                  }
                                },
                                child: Text(
                                  last ? 'پایان راهنما' : 'مرحلهٔ بعد',
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}

class _TourVeilPainter extends CustomPainter {
  const _TourVeilPainter({
    required this.spot,
    required this.veil,
    required this.outline,
  });

  final Rect spot;
  final Color veil;
  final Color outline;

  @override
  void paint(Canvas canvas, Size size) {
    final full = Path()..addRect(Offset.zero & size);
    final hole = Path()
      ..addRRect(
        RRect.fromRectAndRadius(spot.inflate(2), const Radius.circular(20)),
      );
    final shape = Path.combine(PathOperation.difference, full, hole);
    canvas.drawPath(shape, Paint()..color = veil);
    canvas.drawRRect(
      RRect.fromRectAndRadius(spot.inflate(2), const Radius.circular(20)),
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.6
        ..color = outline,
    );
  }

  @override
  bool shouldRepaint(_TourVeilPainter old) =>
      old.spot != spot || old.veil != veil || old.outline != outline;
}
