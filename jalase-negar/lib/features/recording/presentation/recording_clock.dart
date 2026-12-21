import 'package:flutter/material.dart';

import '../../../app/theme.dart';
import '../../../core/utils/format.dart';

/// App-bar control paired with the ongoing notification.
class RecordingClock extends StatelessWidget {
  const RecordingClock({
    super.key,
    required this.elapsed,
    required this.paused,
    this.onToggle,
  });

  final Duration elapsed;
  final bool paused;
  final VoidCallback? onToggle;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final color = onToggle == null || paused ? colors.neutral : colors.danger;
    final action = paused ? 'ادامهٔ ضبط' : 'مکث';
    return Semantics(
      label: 'زمان ضبط ${formatDuration(elapsed)}',
      hint: onToggle == null ? null : action,
      button: onToggle != null,
      onTap: onToggle,
      excludeSemantics: true,
      child: InkWell(
        onTap: onToggle,
        child: SizedBox(
          height: 48,
          child: Center(
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
              decoration: BoxDecoration(
                color: color.withValues(alpha: 0.07),
                border: BorderDirectional(
                  end: BorderSide(color: color, width: 2),
                ),
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  for (final h in [4, 10, 18, 8, 12, 4])
                    Container(
                      width: 2,
                      height: h.toDouble(),
                      margin: const EdgeInsets.symmetric(horizontal: 1),
                      color: color,
                    ),
                  const SizedBox(width: 8),
                  Text(
                    formatDuration(elapsed),
                    textDirection: TextDirection.ltr,
                    style: TextStyle(
                      fontFamily: 'YekanBakh',
                      fontSize: 12.5,
                      fontWeight: FontWeight.w500,
                      fontFeatures: const [FontFeature.tabularFigures()],
                      color: colors.ink,
                    ),
                  ),
                  if (onToggle != null) ...[
                    const SizedBox(width: 6),
                    Icon(
                      paused ? Icons.play_arrow_rounded : Icons.pause_rounded,
                      size: 17,
                      color: color,
                    ),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
