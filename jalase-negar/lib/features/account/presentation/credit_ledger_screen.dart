import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/utils/format.dart';
import '../../plans/data/billing_models.dart';
import '../application/account_providers.dart';

/// The append-only record of bought or gift hours: what was added, what was
/// spent and what is left. Plan allowance is separate (it resets each term).
class CreditLedgerScreen extends ConsumerWidget {
  const CreditLedgerScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final value = ref.watch(creditLedgerProvider);
    return Scaffold(
      appBar: SsAppBar(title: const Text('گردش اعتبار')),
      body: SafeArea(
        top: false,
        child: RefreshIndicator(
          onRefresh: () async => ref.invalidate(creditLedgerProvider),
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
                      const Text('گردش اعتبار دریافت نشد.'),
                      const SizedBox(height: 8),
                      OutlinedButton(
                        onPressed: () => ref.invalidate(creditLedgerProvider),
                        child: const Text('تلاش دوباره'),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            data: (page) => _Body(page: page),
          ),
        ),
      ),
    );
  }
}

class _Body extends StatelessWidget {
  const _Body({required this.page});

  final CreditLedgerPage page;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    return ListView(
      padding: EdgeInsets.fromLTRB(
        16,
        12,
        16,
        24 + MediaQuery.paddingOf(context).bottom,
      ),
      children: [
        SsCard(
          child: Column(
            children: [
              Text(
                'اعتبار اضافهٔ فعلی',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: colors.neutral,
                ),
              ),
              const SizedBox(height: 4),
              Text(
                '${formatCount(page.balanceTokens)} توکن',
                style: theme.textTheme.headlineSmall,
              ),
              const SizedBox(height: 4),
              Text(
                'سهمیهٔ ماهانهٔ پلن جدا شمرده می‌شود و هر دوره از نو شارژ '
                'می‌شود؛ این عدد فقط خریدها و هدیه‌هاست.',
                textAlign: TextAlign.center,
                style: theme.textTheme.bodySmall?.copyWith(
                  color: colors.neutral,
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        if (page.items.isEmpty)
          SsCard(
            child: Column(
              children: [
                Icon(Icons.receipt_long_outlined, color: colors.neutral),
                const SizedBox(height: 8),
                const Text('هنوز حرکتی ثبت نشده است.'),
                const SizedBox(height: 8),
                OutlinedButton(
                  onPressed: () => context.push('/plans'),
                  child: const Text('خرید ساعت اضافه'),
                ),
              ],
            ),
          )
        else
          for (final entry in page.items) ...[
            _LedgerTile(entry: entry),
            const SizedBox(height: 8),
          ],
      ],
    );
  }
}

class _LedgerTile extends StatelessWidget {
  const _LedgerTile({required this.entry});

  final CreditLedgerEntry entry;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    final tone = entry.credit ? colors.success : colors.danger;
    final date = entry.createdAt;
    return SsCard(
      child: Row(
        children: [
          CircleAvatar(
            radius: 16,
            backgroundColor: tone.withValues(alpha: 0.12),
            child: Icon(
              entry.credit ? Icons.add : Icons.remove,
              size: 18,
              color: tone,
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(entry.sourceLabel, style: theme.textTheme.bodyMedium),
                if (entry.description.isNotEmpty)
                  Text(
                    entry.description,
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: colors.neutral,
                    ),
                  ),
                if (date != null)
                  Text(
                    formatJalaliDate(date),
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: colors.neutral,
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(width: 8),
          Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Text(
                '${entry.credit ? '+' : '−'}${formatCount(entry.deltaTokens.abs())}',
                style: theme.textTheme.titleSmall?.copyWith(color: tone),
              ),
              Text(
                'مانده ${formatCount(entry.balanceAfter)}',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: colors.neutral,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
