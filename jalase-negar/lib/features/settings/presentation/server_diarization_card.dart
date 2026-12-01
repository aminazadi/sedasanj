import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../application/server_diarization_controller.dart';

/// Lets the owner opt out of sending meeting audio to the server for speaker
/// diarization. On-device diarization stays available as the fallback.
class ServerDiarizationCard extends ConsumerWidget {
  const ServerDiarizationCard({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final enabled = ref.watch(serverDiarizationEnabledProvider).value ?? true;
    const title = 'پردازش سریع‌تر گویندگان';
    return SsCard(
      title: title,
      trailing: Semantics(
        label: title,
        toggled: enabled,
        child: SsSwitch(
          value: enabled,
          onChanged: (v) =>
              ref.read(serverDiarizationEnabledProvider.notifier).setEnabled(v),
        ),
      ),
      child: Text(
        'با روشن بودن این گزینه، تشخیص گوینده روی سرور صداسنج انجام می‌شود؛ '
        'سریع‌تر است، نام گویندگان را در جلسه‌های طولانی درست‌تر نگه می‌دارد و '
        'گوشی را کمتر گرم می‌کند. برای این کار صدای جلسه به سرور فرستاده می‌شود. '
        'اگر خاموش باشد، تشخیص گوینده فقط روی همین گوشی انجام می‌شود و صدایی از '
        'دستگاه خارج نمی‌شود.',
        style: Theme.of(
          context,
        ).textTheme.bodySmall?.copyWith(color: SsColors.of(context).ink),
      ),
    );
  }
}
