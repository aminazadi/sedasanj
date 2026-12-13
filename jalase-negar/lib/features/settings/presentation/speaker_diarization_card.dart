import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../application/speaker_diarization_controller.dart';

/// The master switch for every speaker feature. When it is off, no speaker
/// pass runs and no audio leaves the phone for diarization.
class SpeakerDiarizationCard extends ConsumerWidget {
  const SpeakerDiarizationCard({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final enabled =
        ref.watch(speakerDiarizationEnabledProvider).asData?.value == true;
    const title = 'تشخیص گویندگان';
    return SsCard(
      title: title,
      trailing: Semantics(
        label: title,
        toggled: enabled,
        child: SsSwitch(
          value: enabled,
          onChanged: (v) => ref
              .read(speakerDiarizationEnabledProvider.notifier)
              .setEnabled(v),
        ),
      ),
      child: Text(
        'نام گوینده در متن زنده و تحلیل گویندگان پس از پایان ضبط. با خاموش بودن '
        'این گزینه، هیچ تحلیل گوینده‌ای انجام نمی‌شود و صدای جلسه برای این کار '
        'فرستاده نمی‌شود.',
        style: Theme.of(
          context,
        ).textTheme.bodySmall?.copyWith(color: SsColors.of(context).ink),
      ),
    );
  }
}
