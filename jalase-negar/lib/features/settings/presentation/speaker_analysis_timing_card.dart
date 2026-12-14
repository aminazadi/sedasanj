import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../meetings/application/meeting_providers.dart';
import '../application/speaker_analysis_timing_controller.dart';

/// Chooses whether the speakers are identified while recording or in one
/// precise pass afterwards.
class SpeakerAnalysisTimingCard extends ConsumerWidget {
  const SpeakerAnalysisTimingCard({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final timing = ref.watch(speakerAnalysisTimingProvider).value;
    final notifier = ref.read(speakerAnalysisTimingProvider.notifier);
    return SsCard(
      title: 'زمان تحلیل گویندگان',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'حین ضبط، گوینده‌ها همان لحظه که صحبت تمام می‌شود مشخص می‌شوند و '
            'پس از پایان ضبط کار دیگری لازم نیست؛ جلسه بدون معطلی آماده فرستادن '
            'است. پس از ضبط، کل صدای جلسه یک‌جا تحلیل می‌شود که دقیق‌تر ولی '
            'کند‌تر است. تحلیل دوباره از جزئیات جلسه در هر دو حالت در دسترس است.',
            style: Theme.of(
              context,
            ).textTheme.bodySmall?.copyWith(color: SsColors.of(context).ink),
          ),
          const SizedBox(height: 12),
          SegmentedButton<SpeakerAnalysisTiming>(
            segments: const [
              ButtonSegment(
                value: SpeakerAnalysisTiming.live,
                label: Text('حین ضبط'),
                icon: Icon(Icons.graphic_eq),
              ),
              ButtonSegment(
                value: SpeakerAnalysisTiming.afterRecording,
                label: Text('پس از ضبط'),
                icon: Icon(Icons.schedule_outlined),
              ),
            ],
            selected: {timing ?? SpeakerAnalysisTiming.live},
            onSelectionChanged: (selection) async {
              await notifier.set(selection.first);
              if (!context.mounted) return;
              // Apply the choice now even if the analysis controller was not
              // running yet: waiting meetings are released in live mode, or
              // analysed in the after-recording mode.
              await ref.read(speakerAnalysisProvider.notifier).kick();
            },
          ),
        ],
      ),
    );
  }
}
