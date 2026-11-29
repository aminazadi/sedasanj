import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/utils/format.dart';
import '../../plans/data/billing_models.dart';
import '../application/account_providers.dart';

/// Every open top-up: bought hours, badge gifts and invite rewards, with what
/// is left of each and when it expires.
class CreditGrantsScreen extends ConsumerWidget {
  const CreditGrantsScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final value = ref.watch(creditGrantsProvider);
    return Scaffold(
      appBar: SsAppBar(title: const Text('اعتبار اضافه')),
      body: SafeArea(
        top: false,
        child: RefreshIndicator(
          onRefresh: () async => ref.invalidate(creditGrantsProvider),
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
                      const Text('اعتبار اضافه دریافت نشد.'),
                      const SizedBox(height: 8),
                      OutlinedButton(
                        onPressed: () => ref.invalidate(creditGrantsProvider),
                        child: const Text('تلاش دوباره'),
                      ),
                    ],
                  ),
                ),
              ],
            ),
            data: (grants) => _Body(grants: grants),
          ),
        ),
      ),
    );
  }
}

class _Body extends StatelessWidget {
  const _Body({required this.grants});

  final CreditGrants grants;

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
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('اعتبار اضافه', style: theme.textTheme.titleMedium),
              const SizedBox(height: 6),
              Text(
                '${formatCount(grants.totalRemainingTokens)} توکن در '
                '${formatCount(grants.items.length)} بسته',
                style: theme.textTheme.headlineSmall,
              ),
              const SizedBox(height: 6),
              Text(
                'این اعتبار بعد از سهمیهٔ ماهانهٔ پلن مصرف می‌شود. بسته‌های '
                'خریداری‌شده منقضی نمی‌شوند؛ هدیهٔ نشان و دعوت ممکن است '
                'تاریخ انقضا داشته باشد.',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: colors.neutral,
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        if (grants.items.isEmpty)
          SsCard(
            child: Column(
              children: [
                Icon(Icons.savings_outlined, color: colors.neutral, size: 32),
                const SizedBox(height: 8),
                const Text('اعتبار اضافه‌ای ندارید'),
                const SizedBox(height: 4),
                Text(
                  'با خرید بستهٔ ساعت، اعتبار به موجودی شما اضافه می‌شود.',
                  textAlign: TextAlign.center,
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: colors.neutral,
                  ),
                ),
                const SizedBox(height: 12),
                OutlinedButton(
                  onPressed: () => context.push('/plans'),
                  child: const Text('خرید ساعت'),
                ),
              ],
            ),
          )
        else
          for (final grant in grants.items) ...[
            _GrantCard(grant: grant),
            const SizedBox(height: 8),
          ],
        const SizedBox(height: 4),
        Align(
          alignment: AlignmentDirectional.centerStart,
          child: TextButton.icon(
            onPressed: () => context.push('/account/credits/ledger'),
            icon: const Icon(Icons.receipt_long_outlined),
            label: const Text('گردش اعتبار'),
          ),
        ),
      ],
    );
  }
}

class _GrantCard extends StatelessWidget {
  const _GrantCard({required this.grant});

  final CreditGrantInfo grant;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    final expires = grant.expiresAt;
    final daysLeft = expires?.difference(DateTime.now()).inDays;
    final expiringSoon = daysLeft != null && daysLeft <= 7;
    return SsCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.bolt_outlined, size: 18, color: colors.primary),
              const SizedBox(width: 6),
              Expanded(
                child: Text(
                  grant.sourceLabel,
                  style: theme.textTheme.titleSmall,
                ),
              ),
              Text(
                '${formatCount(grant.remainingTokens)} از '
                '${formatCount(grant.totalTokens)} توکن',
                style: theme.textTheme.bodySmall,
              ),
            ],
          ),
          const SizedBox(height: 8),
          ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
              value: grant.leftFraction,
              minHeight: 6,
              backgroundColor: colors.line.withValues(alpha: 0.35),
            ),
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              if (grant.createdAt != null)
                Text(
                  'ثبت: ${formatJalaliDay(grant.createdAt!)}',
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: colors.neutral,
                  ),
                ),
              const Spacer(),
              if (expires == null)
                Text(
                  'بدون انقضا',
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: colors.neutral,
                  ),
                )
              else
                Text(
                  expiringSoon
                      ? 'انقضا تا ${toPersianDigits('${daysLeft < 0 ? 0 : daysLeft}')} روز'
                      : 'انقضا: ${formatJalaliDay(expires)}',
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: expiringSoon ? colors.danger : colors.neutral,
                    fontWeight: expiringSoon ? FontWeight.w600 : null,
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }
}
