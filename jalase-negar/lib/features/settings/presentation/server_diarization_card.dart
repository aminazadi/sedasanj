import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/widgets/ss_widgets.dart';
import '../application/server_diarization_controller.dart';

/// Lets the owner opt out of sending meeting audio to the server for speaker
/// diarization. On-device diarization stays available as the fallback.
class ServerDiarizationCard extends ConsumerWidget {
  const ServerDiarizationCard({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final theme = Theme.of(context);
    final enabled = ref.watch(serverDiarizationEnabledProvider).value ?? true;
    final notifier = ref.read(serverDiarizationEnabledProvider.notifier);
    return SsCard(
      title: 'پردازش سریعتر گویندگان',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'با روشن بودن این سوییچ، تشخیص گوینده در جلسه‌های طولانی روی '
            'سرور سداسنج انجام می‌شود: سریع‌تر است، نام گویندگان را درست‌تر '
            'نگه می‌دارد و گوشی را کمتر گرم می‌کند. برای این کار صدای جلسه '
            'به سرور فرستاده می‌شود. اگر خاموش باشد، تشخیص گوینده فقط روی '
            'همین گوشی انجام می‌شود و صدایی از دستگاه خارج نمی‌شود.',
            style: theme.textTheme.bodyMedium,
          ),
          SwitchListTile.adaptive(
            contentPadding: EdgeInsets.zero,
            title: const Text('تشخیص گوینده در سرور'),
            subtitle: Text(
              enabled
                  ? 'پردازش روی سرور انجام می‌شود و گوشی کمتر مشغول می‌شود.'
                  : 'پردازش فقط روی همین گوشی انجام می‌شود.',
            ),
            value: enabled,
            onChanged: (value) => notifier.setEnabled(value),
          ),
        ],
      ),
    );
  }
}
