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
      title: 'تشخیص گوینده روی سرور',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'برای اینکه نام گویندگان در جلسه‌های طولانی دقیق‌تر و سریع‌تر '
            'تشخیص داده شود، صدای جلسه به سرور سداسنج فرستاده می‌شود. '
            'اگر این گزینه خاموش باشد، تشخیص گوینده فقط روی همین گوشی انجام '
            'می‌شود و صدایی از دستگاه خارج نمی‌شود.',
            style: theme.textTheme.bodyMedium,
          ),
          SwitchListTile.adaptive(
            contentPadding: EdgeInsets.zero,
            title: const Text('استفاده از سرور'),
            subtitle: Text(
              enabled
                  ? 'صدای جلسه برای تشخیص گوینده به سرور فرستاده می‌شود.'
                  : 'تشخیص گوینده فقط روی این گوشی انجام می‌شود.',
            ),
            value: enabled,
            onChanged: (value) => notifier.setEnabled(value),
          ),
        ],
      ),
    );
  }
}
