import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/api_client.dart';
import '../../../core/utils/format.dart';
import '../../plans/data/billing_models.dart';
import '../../settings/application/connection_controller.dart';

String _errorText(Object error) => error is ApiException
    ? error.message
    : 'ارتباط با سرور برقرار نشد؛ اینترنت را بررسی کنید و دوباره تلاش کنید.';

/// The icon of a badge, by its admin-assigned code. An unknown code (a badge
/// the admin added later) still gets the generic medal instead of a blank tile.
IconData badgeIcon(String code) => switch (code) {
  'first_meeting' || 'five_meetings' || 'twenty_meetings' => Icons.graphic_eq,
  'first_document' || 'ten_documents' => Icons.description_outlined,
  'three_categories' => Icons.category_outlined,
  'streak_2_weeks' || 'streak_4_weeks' => Icons.local_fire_department_outlined,
  _ => Icons.emoji_events_outlined,
};

/// The badge wall: every badge, what earns it, and how far along the person is.
class BadgesScreen extends ConsumerWidget {
  const BadgesScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final progress = ref.watch(progressProvider);
    final colors = SsColors.of(context);
    final theme = Theme.of(context);
    return Scaffold(
      appBar: SsAppBar(title: const Text('نشان‌های من')),
      body: RefreshIndicator(
        onRefresh: () async => ref.invalidate(progressProvider),
        child: progress.when(
          loading: () => ListView(
            padding: const EdgeInsets.all(16),
            children: [
              SsSkeleton(
                child: SsCard(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Container(
                        width: 120,
                        height: 14,
                        color: SsColors.of(context).selected,
                      ),
                      const SizedBox(height: 10),
                      Container(
                        width: double.infinity,
                        height: 6,
                        color: SsColors.of(context).selected,
                      ),
                      const SizedBox(height: 8),
                      Container(
                        width: 160,
                        height: 10,
                        color: SsColors.of(context).selected,
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 16),
              const SsSectionTitle(title: 'همهٔ نشان‌ها'),
              for (var i = 0; i < 5; i++) ...[
                SsSkeleton(
                  child: SsCard(
                    child: Row(
                      children: [
                        Container(
                          width: 40,
                          height: 40,
                          color: SsColors.of(context).selected,
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Container(
                                width: 140,
                                height: 14,
                                color: SsColors.of(context).selected,
                              ),
                              const SizedBox(height: 6),
                              Container(
                                width: double.infinity,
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
                const SizedBox(height: 8),
              ],
            ],
          ),
          error: (error, _) => ListView(
            padding: const EdgeInsets.all(16),
            children: [
              SsCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(_errorText(error)),
                    const SizedBox(height: 10),
                    OutlinedButton(
                      onPressed: () => ref.invalidate(progressProvider),
                      child: const Text('تلاش دوباره'),
                    ),
                  ],
                ),
              ),
            ],
          ),
          data: (p) {
            final earned = p.badges.where((b) => b.earned).length;
            final total = p.badges.length;
            return ListView(
              physics: const AlwaysScrollableScrollPhysics(),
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
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              'سطح ${toPersianDigits('${p.level}')}',
                              style: theme.textTheme.titleMedium,
                            ),
                          ),
                          Text(
                            '$earned از $total نشان',
                            style: theme.textTheme.bodySmall,
                          ),
                        ],
                      ),
                      const SizedBox(height: 10),
                      ClipRect(
                        child: LinearProgressIndicator(
                          value: p.levelFraction,
                          minHeight: 6,
                          backgroundColor: colors.line,
                          valueColor: AlwaysStoppedAnimation(colors.primary),
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        '${toPersianDigits('${p.xp}')} امتیاز از '
                        '${toPersianDigits('${p.nextLevelXp}')} برای سطح بعد',
                        style: theme.textTheme.bodySmall,
                      ),
                      if (p.streakWeeks > 0) ...[
                        const SizedBox(height: 2),
                        Text(
                          '${toPersianDigits('${p.streakWeeks}')} هفتهٔ پیاپی '
                          'دارای جلسه',
                          style: theme.textTheme.bodySmall,
                        ),
                      ],
                    ],
                  ),
                ),
                const SizedBox(height: 16),
                const SsSectionTitle(title: 'همهٔ نشان‌ها'),
                for (final badge in p.badges) ...[
                  _BadgeRow(badge: badge),
                  const SizedBox(height: 8),
                ],
                TextButton.icon(
                  onPressed: () => context.push('/progress'),
                  icon: const Icon(Icons.card_giftcard_outlined, size: 18),
                  label: const Text('هدیهٔ نشان‌ها و دعوت دوستان'),
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}

class _BadgeRow extends StatelessWidget {
  const _BadgeRow({required this.badge});

  final BadgeInfo badge;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final theme = Theme.of(context);
    final tone = badge.earned ? colors.primary : colors.neutral;
    return SsCard(
      selected: badge.earned,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          BadgeMedallion(code: badge.code, earned: badge.earned, size: 40),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Flexible(
                      child: Text(
                        badge.title,
                        style: theme.textTheme.bodyMedium?.copyWith(
                          color: badge.earned ? colors.ink : null,
                        ),
                      ),
                    ),
                    if (badge.earned) ...[
                      const SizedBox(width: 6),
                      SsBadge(
                        'گرفته‌شده',
                        color: colors.success,
                        icon: Icons.check,
                      ),
                    ],
                  ],
                ),
                const SizedBox(height: 2),
                Text(badge.description, style: theme.textTheme.bodySmall),
                if (!badge.earned) ...[
                  const SizedBox(height: 8),
                  ClipRect(
                    child: LinearProgressIndicator(
                      value: (badge.current / badge.threshold).clamp(0.0, 1.0),
                      minHeight: 4,
                      backgroundColor: colors.line,
                      valueColor: AlwaysStoppedAnimation(
                        tone.withValues(alpha: 0.6),
                      ),
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '${toPersianDigits('${badge.current}')} از '
                    '${toPersianDigits('${badge.threshold}')}',
                    style: theme.textTheme.bodySmall,
                  ),
                ],
                if (badge.rewardTokens > 0) ...[
                  const SizedBox(height: 4),
                  Text(
                    badge.earned
                        ? 'هدیه: ${toPersianDigits('${badge.rewardTokens}')} توکن'
                        : 'جایزه: ${toPersianDigits('${badge.rewardTokens}')} توکن',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: badge.earned ? colors.primaryDark : null,
                    ),
                  ),
                ],
                if (badge.rewardSkipped)
                  Text(
                    'سقف هدیهٔ این ماه پر بود؛ نشان ثبت شد ولی هدیهٔ کامل به آن '
                    'اضافه نشد.',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: colors.danger,
                    ),
                  ),
                if (!badge.active)
                  Text(
                    'این نشان برای کاربران جدید فعال نیست.',
                    style: theme.textTheme.bodySmall,
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// A square medallion for one badge: filled in the brand tone when earned,
/// outlined and muted while locked.
class BadgeMedallion extends StatelessWidget {
  const BadgeMedallion({
    super.key,
    required this.code,
    required this.earned,
    this.size = 34,
  });

  final String code;
  final bool earned;
  final double size;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final tone = earned ? colors.primary : colors.neutral;
    return Container(
      width: size,
      height: size,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        color: earned ? colors.selected : Colors.transparent,
        border: Border.all(color: tone.withValues(alpha: earned ? 0.7 : 0.3)),
        shape: BoxShape.circle,
      ),
      child: Icon(
        badgeIcon(code),
        size: size * 0.5,
        color: tone.withValues(alpha: earned ? 1 : 0.45),
      ),
    );
  }
}
