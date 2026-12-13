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
    final enabled =
        ref.watch(serverDiarizationEnabledProvider).asData?.value == true;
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
        'تشخیص خودکار گوینده روی دستگاه انجام می‌شود. با روشن بودن این گزینه، '
        'وقتی از جزئیات جلسه تحلیل دقیق را درخواست کنید، صدای جلسه با مجوز ارسال '
        'به مقصد تعیین‌شده فرستاده می‌شود. اگر سرور در دسترس نباشد، برنامه تحلیل '
        'روی دستگاه را امتحان می‌کند.',
        style: Theme.of(
          context,
        ).textTheme.bodySmall?.copyWith(color: SsColors.of(context).ink),
      ),
    );
  }
}
