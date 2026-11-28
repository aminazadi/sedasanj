import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_toast.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/api_client.dart';
import '../../../core/utils/format.dart';
import '../../plans/data/billing_models.dart';
import '../../settings/application/connection_controller.dart';
import '../application/account_providers.dart';

/// Every phone still signed in to this personal account. A lost phone can be
/// signed out from here; the phone in hand is never signed out by this screen.
class DevicesScreen extends ConsumerStatefulWidget {
  const DevicesScreen({super.key});

  @override
  ConsumerState<DevicesScreen> createState() => _DevicesScreenState();
}

class _DevicesScreenState extends ConsumerState<DevicesScreen> {
  String? _revoking;

  Future<void> _revoke(DeviceSession session) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('خروج این دستگاه'),
        content: Text(
          '«${session.title}» از حساب خارج می‌شود و برای استفاده دوباره باید '
          'با شمارهٔ موبایل وارد شود.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('انصراف'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('خروج'),
          ),
        ],
      ),
    );
    if (confirmed != true) return;
    setState(() => _revoking = session.id);
    try {
      final client = await ref.read(personalClientProvider.future);
      await client.revokeSession(session.id);
      ref.invalidate(sessionsProvider);
      if (!mounted) return;
      await SsToastHost.show(context, 'دستگاه خارج شد.');
    } on Object catch (error) {
      if (!mounted) return;
      final message = error is ApiException
          ? error.message
          : 'خروج دستگاه انجام نشد؛ اینترنت را بررسی کنید و دوباره تلاش کنید.';
      await SsToastHost.show(context, message);
    } finally {
      if (mounted) setState(() => _revoking = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final value = ref.watch(sessionsProvider);
    return Scaffold(
      appBar: SsAppBar(title: const Text('دستگاه‌های واردشده')),
      body: SafeArea(
        top: false,
        child: RefreshIndicator(
          onRefresh: () async => ref.invalidate(sessionsProvider),
          child: value.when(
            loading: () => const Center(child: CircularProgressIndicator()),
            error: (error, _) => ListView(
              padding: const EdgeInsets.all(16),
              children: [
                SsCard(
                  child: Column(
                    children: [
                      const Icon(Icons.cloud_off_outlined),
                      const SizedBox(height: 8),
                      const Text('فهرست دستگاه‌ها دریافت نشد.'),
                      const SizedBox(height: 8),
                      OutlinedButton(
                        onPressed: () => ref.invalidate(sessionsProvider),
                        child: const Text('تلاش دوباره'),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            data: (sessions) => ListView(
              padding: EdgeInsets.fromLTRB(
                16,
                12,
                16,
                24 + MediaQuery.paddingOf(context).bottom,
              ),
              children: [
                Text(
                  'اگر گوشی‌ای را گم کرده‌اید یا دیگر استفاده نمی‌کنید، از اینجا '
                  'خارجش کنید. تغییر رمز یا شماره لازم نیست.',
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                    color: SsColors.of(context).neutral,
                  ),
                ),
                const SizedBox(height: 12),
                for (final session in sessions) ...[
                  _SessionCard(
                    session: session,
                    busy: _revoking == session.id,
                    onRevoke: session.current ? null : () => _revoke(session),
                  ),
                  const SizedBox(height: 8),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _SessionCard extends StatelessWidget {
  const _SessionCard({
    required this.session,
    required this.busy,
    required this.onRevoke,
  });

  final DeviceSession session;
  final bool busy;
  final VoidCallback? onRevoke;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    return SsCard(
      child: Row(
        children: [
          Icon(
            session.current ? Icons.phone_android : Icons.smartphone,
            color: session.current ? colors.primary : colors.neutral,
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Flexible(
                      child: Text(
                        session.title,
                        style: theme.textTheme.titleSmall,
                      ),
                    ),
                    if (session.current) ...[
                      const SizedBox(width: 6),
                      SsBadge('این دستگاه', color: colors.primary),
                    ],
                  ],
                ),
                const SizedBox(height: 2),
                Text(
                  session.lastUsedAt == null
                      ? 'آخرین استفاده ثبت نشده'
                      : 'آخرین استفاده: ${formatJalaliDate(session.lastUsedAt!)}',
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: colors.neutral,
                  ),
                ),
              ],
            ),
          ),
          if (onRevoke != null)
            busy
                ? const SizedBox(
                    width: 20,
                    height: 20,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : TextButton(onPressed: onRevoke, child: const Text('خروج')),
        ],
      ),
    );
  }
}
