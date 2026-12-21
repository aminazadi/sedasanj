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
            'برای تحلیل حین ضبط، «نوشتن نام گوینده در متن» را روشن کنید. '
            'پس از هر بخش گفتار، صداها روی دستگاه و در محدودهٔ پردازندهٔ انتخابی شما تفکیک می‌شوند. '
            'صداهای ثبت‌نشده با شماره نمایش داده می‌شوند. '
            'در حالت «پس از ضبط»، کل فایل یک‌جا تحلیل می‌شود. در هر دو حالت می‌توانید تحلیل را از جزئیات جلسه تکرار کنید.',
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
