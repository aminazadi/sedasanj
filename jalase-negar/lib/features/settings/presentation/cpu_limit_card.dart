import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/cpu_budget.dart';
import '../../../core/utils/format.dart';

/// Lets the owner choose how many processor cores the app may use for all its
/// work, from 1 up to all but one of the phone's cores.
class CpuLimitCard extends ConsumerWidget {
  const CpuLimitCard({super.key, this.processors});

  /// Overrides the phone's core count (tests).
  final int? processors;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    final max = maxCpuCores(processors);
    final budget = ref.watch(cpuBudgetProvider).value;
    final cores = clampCpuCores(budget?.cores, processors);
    final notifier = ref.read(cpuBudgetProvider.notifier);
    final coresLabel = toPersianDigits('$cores');
    final maxLabel = toPersianDigits('$max');
    final single = max == 1;
    return SsCard(
      title: 'سهم پردازنده',
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'تعیین کنید جلسه‌نگار برای کارهای سنگینش (متن زنده، تشخیص گوینده، '
            'تشخیص صداهایی مثل خنده و تحلیل دقیق) از چند هستهٔ گوشی استفاده کند. '
            'عدد بیشتر سریع‌تر است ولی گوشی را گرم‌تر و باتری را زودتر خالی می‌کند.'
            '${single ? '' : ' یک هسته برای خود گوشی و صفحه آزاد می‌ماند.'}',
            style: theme.textTheme.bodyMedium,
          ),
          const SizedBox(height: 14),
          Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Expanded(
                child: Text.rich(
                  TextSpan(
                    children: [
                      TextSpan(
                        text: coresLabel,
                        style: theme.textTheme.headlineMedium?.copyWith(
                          height: 1.2,
                        ),
                      ),
                      TextSpan(
                        text: ' هسته',
                        style: theme.textTheme.titleSmall,
                      ),
                    ],
                  ),
                ),
              ),
              if (!single)
                Padding(
                  padding: const EdgeInsets.only(bottom: 4),
                  child: Text(
                    'حداکثر $maxLabel',
                    style: theme.textTheme.bodySmall,
                  ),
                ),
            ],
          ),
          if (max == 1)
            _CpuNote(
              icon: Icons.memory_rounded,
              text: 'این گوشی فقط یک هسته را می‌تواند به برنامه بدهد.',
            )
          else ...[
            SizedBox(
              height: 40,
              child: SliderTheme(
                data: SliderTheme.of(context).copyWith(
                  trackHeight: 8,
                  trackShape: const _CpuTrackShape(),
                  thumbShape: const _CpuThumbShape(),
                  overlayShape: SliderComponentShape.noOverlay,
                  activeTrackColor: colors.primary,
                  inactiveTrackColor: colors.line,
                  thumbColor: colors.canvas,
                  tickMarkShape: const RoundSliderTickMarkShape(
                    tickMarkRadius: 1.4,
                  ),
                  activeTickMarkColor: colors.canvas.withValues(alpha: 0.7),
                  inactiveTickMarkColor: colors.lineStrong,
                  showValueIndicator: ShowValueIndicator.never,
                ),
                child: Slider(
                  min: 1,
                  max: max.toDouble(),
                  divisions: max - 1,
                  value: cores.toDouble(),
                  label: coresLabel,
                  semanticFormatterCallback: (value) =>
                      '${toPersianDigits('${value.round()}')} هسته',
                  onChanged: (value) => notifier.setCores(value.round()),
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 10),
              child: Row(
                children: [
                  Text('کم‌مصرف', style: theme.textTheme.labelSmall),
                  const Spacer(),
                  Text('سریع‌تر', style: theme.textTheme.labelSmall),
                ],
              ),
            ),
          ],
          const SizedBox(height: 12),
          _CpuNote(
            icon: Icons.schedule_rounded,
            text: 'تغییر از ضبط یا تحلیل بعدی اعمال می‌شود.',
          ),
        ],
      ),
    );
  }
}

/// Quiet footnote strip inside the processor card.
class _CpuNote extends StatelessWidget {
  const _CpuNote({required this.icon, required this.text});

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
      decoration: BoxDecoration(
        color: colors.selected.withValues(alpha: 0.45),
        borderRadius: const BorderRadius.all(Radius.circular(6)),
        border: Border.all(color: colors.line),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 15, color: colors.primary),
          const SizedBox(width: 6),
          Expanded(
            child: Text(
              text,
              style: theme.textTheme.bodySmall?.copyWith(color: colors.ink),
            ),
          ),
        ],
      ),
    );
  }
}

/// Stadium track whose filled part carries a soft brand sheen instead of a
/// flat color, mirrored for right-to-left layouts.
class _CpuTrackShape extends SliderTrackShape with BaseSliderTrackShape {
  const _CpuTrackShape();

  @override
  bool get isRounded => true;

  @override
  void paint(
    PaintingContext context,
    Offset offset, {
    required RenderBox parentBox,
    required SliderThemeData sliderTheme,
    required Animation<double> enableAnimation,
    required TextDirection textDirection,
    required Offset thumbCenter,
    Offset? secondaryOffset,
    bool isDiscrete = false,
    bool isEnabled = false,
  }) {
    final track = getPreferredRect(
      parentBox: parentBox,
      offset: offset,
      sliderTheme: sliderTheme,
      isEnabled: isEnabled,
      isDiscrete: isDiscrete,
    );
    final canvas = context.canvas;
    final radius = Radius.circular(track.height / 2);
    canvas.drawRRect(
      RRect.fromRectAndRadius(track, radius),
      Paint()..color = sliderTheme.inactiveTrackColor!,
    );
    final rtl = textDirection == TextDirection.rtl;
    final active = rtl
        ? Rect.fromLTRB(thumbCenter.dx, track.top, track.right, track.bottom)
        : Rect.fromLTRB(track.left, track.top, thumbCenter.dx, track.bottom);
    if (active.width <= 0) return;
    final base = sliderTheme.activeTrackColor!;
    final paint = Paint()
      ..shader = LinearGradient(
        begin: rtl ? Alignment.centerRight : Alignment.centerLeft,
        end: rtl ? Alignment.centerLeft : Alignment.centerRight,
        colors: [base, Color.lerp(base, Colors.white, 0.28)!],
      ).createShader(track);
    canvas.drawRRect(RRect.fromRectAndRadius(active, radius), paint);
  }
}

/// Knob with a brand ring and a halo that grows while the thumb is held.
class _CpuThumbShape extends SliderComponentShape {
  const _CpuThumbShape();

  @override
  Size getPreferredSize(bool isEnabled, bool isDiscrete) =>
      const Size.fromRadius(12);

  @override
  void paint(
    PaintingContext context,
    Offset center, {
    required Animation<double> activationAnimation,
    required Animation<double> enableAnimation,
    required bool isDiscrete,
    required TextPainter labelPainter,
    required RenderBox parentBox,
    required SliderThemeData sliderTheme,
    required TextDirection textDirection,
    required double value,
    required double textScaleFactor,
    required Size sizeWithOverflow,
  }) {
    final canvas = context.canvas;
    final ring = sliderTheme.activeTrackColor!;
    final pressed = Curves.easeOutCubic.transform(activationAnimation.value);
    canvas.drawCircle(
      center,
      12 + 6 * pressed,
      Paint()..color = ring.withValues(alpha: 0.12 + 0.08 * pressed),
    );
    canvas.drawCircle(center, 9, Paint()..color = sliderTheme.thumbColor!);
    canvas.drawCircle(
      center,
      9,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = 2.5
        ..color = ring,
    );
  }
}
