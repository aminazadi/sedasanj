import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_toast.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/api_client.dart';
import '../../../core/utils/format.dart';
import '../../plans/data/billing_models.dart';
import '../../settings/application/connection_controller.dart';
import '../../settings/application/org_access.dart';
import '../application/account_providers.dart';
import '../../app_lock/presentation/app_lock_settings_card.dart';
import '../../auth/presentation/delete_account_screen.dart';
import '../../auth/presentation/social_sign_in.dart';
import '../../settings/presentation/theme_mode_card.dart';
import 'badges_screen.dart';

String _errorText(Object error) => switch (error) {
  ApiException(:final message) => message,
  StateError() => 'دریافت اطلاعات طول کشید؛ دوباره تلاش کنید.',
  _ => 'ارتباط با سرور برقرار نشد؛ اینترنت را بررسی کنید و دوباره تلاش کنید.',
};

/// The account hub: who you are, what is left this term, and every commercial
/// action (renew, buy hours, receipts, invites) one tap from the home screen.
class AccountScreen extends ConsumerWidget {
  const AccountScreen({super.key});

  Future<void> _editName(
    BuildContext context,
    WidgetRef ref,
    String current,
  ) async {
    final controller = TextEditingController(text: current);
    final name = await showDialog<String>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('ویرایش نام'),
        content: TextField(
          controller: controller,
          autofocus: true,
          textInputAction: TextInputAction.done,
          decoration: const InputDecoration(
            labelText: 'نام نمایشی',
            helperText: 'این نام در حساب و فاکتورها دیده می‌شود.',
          ),
          onSubmitted: (value) => Navigator.of(dialogContext).pop(value),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(),
            child: const Text('انصراف'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(controller.text),
            child: const Text('ذخیره'),
          ),
        ],
      ),
    );
    controller.dispose();
    final trimmed = name?.trim() ?? '';
    if (trimmed.length < 2 || trimmed == current) return;
    try {
      final client = await ref.read(personalClientProvider.future);
      await client.updateDisplayName(trimmed);
      ref.invalidate(personalProfileProvider);
      if (context.mounted) {
        await SsToastHost.show(context, 'نام حساب به‌روز شد.');
      }
    } on Object catch (error) {
      if (context.mounted) {
        await SsToastHost.show(context, _errorText(error));
      }
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final connection = ref.watch(connectionControllerProvider);
    return connection.when(
      loading: () => const Center(child: SsProcessingMark(size: 30)),
      error: (error, _) => _RetryCard(
        message: _errorText(error),
        onRetry: () => ref.invalidate(connectionControllerProvider),
      ),
      data: (state) {
        final signedIn = state.connection?.personal == true;
        if (!signedIn) return const _SignedOutAccount();
        return _SignedInAccount(
          onEditName: (name) => _editName(context, ref, name),
        );
      },
    );
  }
}

class _SignedOutAccount extends StatelessWidget {
  const _SignedOutAccount();

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return ListView(
      padding: EdgeInsets.fromLTRB(
        16,
        16,
        16,
        24 + MediaQuery.paddingOf(context).bottom,
      ),
      children: [
        SsCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('حساب شخصی ندارید', style: theme.textTheme.titleMedium),
              const SizedBox(height: 6),
              Text(
                'با شمارهٔ موبایل وارد شوید تا ساعت‌های باقی‌مانده، خریدها و '
                'رسیدهایتان همین‌جا باشد.',
                style: theme.textTheme.bodySmall,
              ),
              const SizedBox(height: 14),
              FilledButton(
                onPressed: () => context.push('/login?back=1'),
                child: const Text('ورود یا ثبت‌نام'),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        _Tile(
          icon: Icons.workspace_premium_outlined,
          title: 'پلن‌ها و ساعت اضافه',
          subtitle: 'قیمت‌ها و ساعت هر پلن را ببینید.',
          onTap: () => context.push('/plans'),
        ),
        _Tile(
          icon: Icons.help_outline,
          title: 'راهنما',
          subtitle: 'آموزش ضبط، ارسال و خرید.',
          onTap: () => context.push('/guide'),
        ),
        const SizedBox(height: 12),
        const _AppearanceCard(),
      ],
    );
  }
}

class _SignedInAccount extends ConsumerWidget {
  const _SignedInAccount({required this.onEditName});

  final ValueChanged<String> onEditName;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final profile = ref.watch(personalProfileProvider);
    final subscription = ref.watch(subscriptionProvider);
    final usage = ref.watch(usageProvider);
    final theme = Theme.of(context);

    return RefreshIndicator(
      onRefresh: () async {
        ref
          ..invalidate(personalProfileProvider)
          ..invalidate(subscriptionProvider)
          ..invalidate(usageProvider);
        await ref.read(personalProfileProvider.future);
      },
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: EdgeInsets.fromLTRB(
          16,
          16,
          16,
          24 + MediaQuery.paddingOf(context).bottom,
        ),
        children: [
          profile.when(
            loading: () => SsSkeleton(
              child: SsCard(
                child: Row(
                  children: [
                    Container(
                      width: 56,
                      height: 56,
                      color: SsColors.of(context).selected,
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Container(
                            width: 140,
                            height: 14,
                            color: SsColors.of(context).selected,
                          ),
                          const SizedBox(height: 8),
                          Container(
                            width: 100,
                            height: 10,
                            color: SsColors.of(context).selected,
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
            error: (error, _) => _RetryCard(
              message: _errorText(error),
              onRetry: () => ref.invalidate(personalProfileProvider),
            ),
            data: (p) => _IdentityCard(
              profile: p,
              onEdit: () => onEditName(p.displayName ?? ''),
            ),
          ),
          const SizedBox(height: 12),
          _BalanceCard(
            usage: usage,
            subscription: subscription,
            onRetryUsage: () => ref.invalidate(usageProvider),
            onRetrySubscription: () => ref.invalidate(subscriptionProvider),
          ),
          const SizedBox(height: 12),
          const _BadgesCard(),
          const SizedBox(height: 12),
          const _AccountLinks(),
          if (ref.watch(personalClientProvider).asData?.value
              case final client?)
            SocialSignIn(key: ObjectKey(client), client: client, manage: true),
          const SizedBox(height: 12),
          const _AppearanceCard(),
          const SizedBox(height: 12),
          const _AccountControls(),
          const SizedBox(height: 12),
          Text(
            'هیچ مبلغی خودکار کسر نمی‌شود؛ تمدید فقط با پرداخت خودتان انجام '
            'می‌شود.',
            style: theme.textTheme.bodySmall?.copyWith(
              color: SsColors.of(context).neutral,
            ),
          ),
        ],
      ),
    );
  }
}

/// A minimal badge shelf: level, the count, and the earned medallions in a row.
/// Every detail (progress, prizes, the locked ones) lives on `/account/badges`.
class _BadgesCard extends ConsumerWidget {
  const _BadgesCard();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final progress = ref.watch(progressProvider);
    final colors = SsColors.of(context);
    final theme = Theme.of(context);
    final p = progress.value;
    final earned = p == null
        ? const <BadgeInfo>[]
        : p.badges.where((b) => b.earned).toList();
    final earnedCount = earned.length;
    final total = p?.badges.length ?? 0;
    return SsCard(
      title: 'نشان‌ها',
      trailing: p == null
          ? null
          : SsBadge('سطح ${toPersianDigits('${p.level}')}'),
      onTap: () => context.push('/account/badges'),
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (p == null)
            progress.hasError
                ? Text(
                    'نشان‌ها دریافت نشد؛ دوباره تلاش کنید.',
                    style: theme.textTheme.bodySmall,
                  )
                : SsSkeleton(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            for (var i = 0; i < 5; i++) ...[
                              Container(
                                width: 30,
                                height: 30,
                                color: colors.selected,
                              ),
                              const SizedBox(width: 6),
                            ],
                          ],
                        ),
                        const SizedBox(height: 10),
                        Container(
                          width: 140,
                          height: 10,
                          color: colors.selected,
                        ),
                      ],
                    ),
                  )
          else ...[
            Row(
              children: [
                for (final badge in earned.take(5)) ...[
                  BadgeMedallion(code: badge.code, earned: true, size: 30),
                  const SizedBox(width: 6),
                ],
                if (earned.isEmpty)
                  Text(
                    'هنوز نشانی نگرفته‌اید؛ با ضبط اولین جلسه شروع کنید.',
                    style: theme.textTheme.bodySmall,
                  ),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: Text(
                    earned.isEmpty
                        ? 'اهداف بعدی: ${p.badges.take(3).map((b) => b.title).join('، ')}'
                        : '${toPersianDigits('$earnedCount')} از '
                              '${toPersianDigits('$total')} نشان',
                    style: theme.textTheme.bodySmall,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
                Text(
                  'همهٔ نشان‌ها',
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: colors.primary,
                  ),
                ),
                Icon(Icons.chevron_right, size: 18, color: colors.neutral),
              ],
            ),
          ],
        ],
      ),
    );
  }
}

/// The other account destinations: credits, documents, usage and devices.
/// (Plan, receipts, organization and appearance each have their own place on
/// the hub — receipts sit next to the purchase button on the balance card.)
class _AccountLinks extends StatelessWidget {
  const _AccountLinks();

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        _Tile(
          icon: Icons.savings_outlined,
          title: 'اعتبار اضافه',
          subtitle: 'بسته‌های خریداری‌شده، هدیه‌ها و تاریخ انقضای هر کدام.',
          onTap: () => context.push('/account/credits'),
        ),
        _Tile(
          icon: Icons.folder_copy_outlined,
          title: 'کتابخانهٔ اسناد',
          subtitle: 'همهٔ سندهای ساخته‌شده، جدا از جلسه‌ها.',
          onTap: () => context.push('/documents'),
        ),
        _Tile(
          icon: Icons.insights_outlined,
          title: 'تاریخچهٔ مصرف',
          subtitle: 'ساعت پردازش هر روز و توکن مصرف‌شده.',
          onTap: () => context.push('/account/usage'),
        ),
        _Tile(
          icon: Icons.devices_outlined,
          title: 'دستگاه‌های واردشده',
          subtitle:
              'گوشی‌هایی که به این حساب وارد شده‌اند؛ دستگاه گم‌شده را خارج کنید.',
          onTap: () => context.push('/account/devices'),
        ),
        _Tile(
          icon: Icons.help_outline,
          title: 'راهنما و پشتیبانی',
          subtitle: 'آموزش‌ها، پرسش‌های خرید و کدهای خطا.',
          onTap: () => context.push('/guide'),
        ),
      ],
    );
  }
}

/// Appearance and app lock: real settings that belong to this device, moved
/// off the settings screen now that it is about recording and models.
class _AppearanceCard extends StatelessWidget {
  const _AppearanceCard();

  @override
  Widget build(BuildContext context) {
    return const Column(
      children: [AppLockSettingsCard(), SizedBox(height: 12), ThemeModeCard()],
    );
  }
}

/// What a signed-in person may do to this sign-in: sign out of this phone, or
/// delete the account for good. The device pairing and the account's identity
/// live in the account tab of settings and in the header above.
class _AccountControls extends ConsumerWidget {
  const _AccountControls();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final colors = SsColors.of(context);
    final theme = Theme.of(context);
    // Signing out also unlinks a linked organization; say so before the
    // dialog, so nobody loses the pairing without reading it.
    final linkedOrg =
        ref.watch(orgAccessProvider).value?.kind ==
        OrgAccessKind.personalLinked;
    return SsCard(
      title: 'خروج و حذف حساب',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'خروج فقط توکن را از این گوشی پاک می‌کند؛ جلسه‌های روی گوشی '
            'می‌مانند. حذف حساب همهٔ داده‌های شخصی را برای همیشه پاک می‌کند.',
            style: theme.textTheme.bodySmall?.copyWith(color: colors.neutral),
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: OutlinedButton(
                  onPressed: () =>
                      _confirmSignOut(context, ref, linkedOrg: linkedOrg),
                  child: const Text('خروج از حساب'),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: TextButton(
                  onPressed: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const DeleteAccountScreen(),
                    ),
                  ),
                  child: Text(
                    'حذف حساب',
                    style: TextStyle(color: colors.danger),
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

Future<void> _confirmSignOut(
  BuildContext context,
  WidgetRef ref, {
  required bool linkedOrg,
}) async {
  final ok = await showDialog<bool>(
    context: context,
    builder: (ctx) => AlertDialog(
      title: const Text('خروج از حساب'),
      content: Text(
        linkedOrg
            ? 'از حساب شخصی روی این گوشی خارج می‌شوید و برای استفاده دوباره '
                  'باید با شمارهٔ موبایل وارد شوید. اتصال به سازمان هم قطع '
                  'می‌شود؛ جلسه‌های روی گوشی حذف نمی‌شوند.'
            : 'از حساب شخصی روی این گوشی خارج می‌شوید و برای استفاده دوباره '
                  'باید با شمارهٔ موبایل وارد شوید. جلسه‌های روی گوشی حذف '
                  'نمی‌شوند.',
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(ctx, false),
          child: const Text('انصراف'),
        ),
        FilledButton(
          onPressed: () => Navigator.pop(ctx, true),
          child: const Text('خروج'),
        ),
      ],
    ),
  );
  if (ok != true) return;
  await ref.read(connectionControllerProvider.notifier).disconnect();
  ref
    ..invalidate(personalProfileProvider)
    ..invalidate(subscriptionProvider)
    ..invalidate(usageProvider);
}

class _IdentityCard extends StatelessWidget {
  const _IdentityCard({required this.profile, required this.onEdit});

  final PersonalProfile profile;
  final VoidCallback onEdit;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final theme = Theme.of(context);
    final name = profile.displayName?.trim().isNotEmpty == true
        ? profile.displayName!.trim()
        : 'کاربر جلسه‌نگار';
    return SsCard(
      child: Row(
        children: [
          Container(
            width: 52,
            height: 52,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: colors.selected,
              border: Border.all(color: colors.line),
            ),
            child: Text(
              name.characters.first,
              style: theme.textTheme.titleLarge?.copyWith(
                color: colors.primaryDark,
              ),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(name, style: theme.textTheme.titleMedium),
                if (profile.mobile != null) ...[
                  const SizedBox(height: 2),
                  Text(
                    profile.mobile!,
                    style: theme.textTheme.bodySmall,
                    textDirection: TextDirection.ltr,
                  ),
                ],
              ],
            ),
          ),
          IconButton(
            onPressed: onEdit,
            tooltip: 'ویرایش نام',
            icon: const Icon(Icons.edit_outlined),
          ),
        ],
      ),
    );
  }
}

class _BalanceCard extends StatelessWidget {
  const _BalanceCard({
    required this.usage,
    required this.subscription,
    required this.onRetryUsage,
    required this.onRetrySubscription,
  });

  final AsyncValue<UsageInfo> usage;
  final AsyncValue<SubscriptionInfo> subscription;
  final VoidCallback onRetryUsage;
  final VoidCallback onRetrySubscription;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final theme = Theme.of(context);

    final usageError = usage.hasError;
    final subError = subscription.hasError;
    if (usageError || subError) {
      return _RetryCard(
        message: _errorText(usage.error ?? subscription.error!),
        onRetry: () {
          onRetryUsage();
          onRetrySubscription();
        },
      );
    }
    if (usage.isLoading || subscription.isLoading) {
      return SsSkeleton(
        child: SsCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                width: 120,
                height: 14,
                color: SsColors.of(context).selected,
              ),
              const SizedBox(height: 12),
              Container(
                width: double.infinity,
                height: 10,
                color: SsColors.of(context).selected,
              ),
              const SizedBox(height: 8),
              Container(
                width: 180,
                height: 10,
                color: SsColors.of(context).selected,
              ),
            ],
          ),
        ),
      );
    }

    final u = usage.requireValue;
    final s = subscription.requireValue;
    final planName = s.planName ?? 'بدون پلن';
    final total = u.planHours + u.bonusHours;
    final fraction = total <= 0
        ? 0.0
        : (u.totalRemainingHours / total).clamp(0.0, 1.0);
    final low = !u.unlimited && u.totalRemainingHours <= 1;

    return SsCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(planName, style: theme.textTheme.titleMedium),
              ),
              SsBadge(
                s.statusLabel,
                color: switch (s.status) {
                  'active' || 'trialing' => colors.success,
                  'grace' => colors.warning,
                  _ => colors.danger,
                },
              ),
            ],
          ),
          if (!s.missing && (s.perpetual || s.periodEnd != null)) ...[
            const SizedBox(height: 4),
            Text(
              s.perpetual
                  ? 'این پلن تاریخ پایان ندارد و همیشه فعال است.'
                  : s.status == 'expired' || s.status == 'canceled'
                  ? 'دوره در ${formatJalaliDay(s.periodEnd!)} تمام شد.'
                  : s.cancelAtPeriodEnd
                  ? 'تا ${formatJalaliDay(s.periodEnd!)} فعال است و تمدید نمی‌شود.'
                  : 'دورهٔ فعلی تا ${formatJalaliDay(s.periodEnd!)}',
              style: theme.textTheme.bodySmall,
            ),
          ],
          const SizedBox(height: 14),
          if (u.unlimited)
            Text('ساعت نامحدود', style: theme.textTheme.headlineSmall)
          else ...[
            Row(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                Text(
                  formatHours(u.totalRemainingHours),
                  style: theme.textTheme.headlineMedium?.copyWith(
                    color: low ? colors.danger : colors.ink,
                  ),
                ),
                const SizedBox(width: 6),
                Padding(
                  padding: const EdgeInsets.only(bottom: 4),
                  child: Text(
                    'ساعت باقی‌مانده',
                    style: theme.textTheme.bodySmall,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            ClipRect(
              child: LinearProgressIndicator(
                value: fraction,
                minHeight: 6,
                backgroundColor: colors.line,
                valueColor: AlwaysStoppedAnimation(
                  low ? colors.danger : colors.primary,
                ),
              ),
            ),
            const SizedBox(height: 8),
            Text(
              '${formatHours(u.planRemainingHours)} ساعت از پلن + '
              '${formatHours(u.bonusHours)} ساعت اضافه',
              style: theme.textTheme.bodySmall,
            ),
            if (low) ...[
              const SizedBox(height: 6),
              Text(
                'ساعت‌تان رو به پایان است؛ برای ادامهٔ ارسال جلسه‌ها تمدید کنید.',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: colors.danger,
                ),
              ),
            ],
          ],
          const SizedBox(height: 14),
          Row(
            children: [
              Expanded(
                child: FilledButton(
                  onPressed: () => context.push('/plans'),
                  child: Text(
                    s.missing || s.status == 'expired' || s.status == 'canceled'
                        ? 'خرید پلن'
                        : 'تمدید و خرید',
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: OutlinedButton(
                  onPressed: () => context.push('/account/orders'),
                  child: const Text('رسیدها'),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _Tile extends StatelessWidget {
  const _Tile({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.onTap,
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: SsCard(
        onTap: onTap,
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        child: Row(
          children: [
            Icon(icon, color: colors.primary, size: 22),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, style: theme.textTheme.bodyMedium),
                  const SizedBox(height: 2),
                  Text(subtitle, style: theme.textTheme.bodySmall),
                ],
              ),
            ),
            Icon(Icons.chevron_right, color: colors.neutral, size: 20),
          ],
        ),
      ),
    );
  }
}

class _RetryCard extends StatelessWidget {
  const _RetryCard({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) => SsCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(message),
        const SizedBox(height: 10),
        OutlinedButton(onPressed: onRetry, child: const Text('تلاش دوباره')),
      ],
    ),
  );
}
