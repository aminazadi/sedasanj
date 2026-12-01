import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:share_plus/share_plus.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_toast.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/api_client.dart';
import '../../../core/utils/format.dart';
import '../../settings/application/connection_controller.dart';
import '../data/billing_models.dart';

String _errorText(Object error) => error is ApiException
    ? error.message
    : 'ارتباط با سرور برقرار نشد؛ اینترنت را بررسی کنید و دوباره تلاش کنید.';

/// Level, badges, the month's gift allowance and friend invites.
class ProgressScreen extends ConsumerStatefulWidget {
  const ProgressScreen({super.key});

  @override
  ConsumerState<ProgressScreen> createState() => _ProgressScreenState();
}

class _ProgressScreenState extends ConsumerState<ProgressScreen> {
  final _code = TextEditingController();
  bool _celebrated = false;
  bool _busy = false;

  @override
  void dispose() {
    _code.dispose();
    super.dispose();
  }

  Future<void> _redeem() async {
    if (_busy || _code.text.trim().length < 6) return;
    setState(() => _busy = true);
    try {
      final client = await ref.read(personalClientProvider.future);
      await client.redeemInvite(_code.text);
      _code.clear();
      ref
        ..invalidate(usageProvider)
        ..invalidate(personalProfileProvider)
        ..invalidate(inviteProvider)
        ..invalidate(progressProvider);
      if (mounted) {
        await SsToastHost.show(context, 'کد دعوت ثبت شد؛ ساعت هدیه اضافه شد.');
      }
    } on Object catch (error) {
      if (mounted) await SsToastHost.show(context, _errorText(error));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final progress = ref.watch(progressProvider);
    final invite = ref.watch(inviteProvider);
    progress.whenData((p) {
      if (!_celebrated && p.newlyEarned.isNotEmpty) {
        _celebrated = true;
        WidgetsBinding.instance.addPostFrameCallback((_) {
          if (!mounted) return;
          SsToastHost.show(context, 'نشان جدید: ${p.newlyEarned.join('، ')}');
          // The gift changed the hours shown in settings and on the plan page.
          ref
            ..invalidate(usageProvider)
            ..invalidate(personalProfileProvider);
          // Tell the server the notice was shown so it is not repeated.
          ref
              .read(personalClientProvider.future)
              .then((client) => client.markProgressSeen())
              .catchError((Object _) {});
        });
      }
    });
    return Scaffold(
      appBar: SsAppBar(title: const Text('پیشرفت من')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          progress.when(
            loading: () => SsSkeleton(
              child: SsCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Container(
                      width: 160,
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
                      width: 200,
                      height: 10,
                      color: SsColors.of(context).selected,
                    ),
                  ],
                ),
              ),
            ),
            error: (e, _) => SsCard(child: Text(_errorText(e))),
            data: (p) => Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _LevelCard(progress: p),
                const SizedBox(height: 12),
                const SsSectionTitle(title: 'نشان‌ها'),
                for (final badge in p.badges) _BadgeTile(badge: badge),
              ],
            ),
          ),
          const SizedBox(height: 12),
          const SsSectionTitle(title: 'دعوت دوستان'),
          invite.when(
            loading: () => SsSkeleton(
              child: SsCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Container(
                      width: 120,
                      height: 14,
                      color: SsColors.of(context).selected,
                    ),
                    const SizedBox(height: 8),
                    Container(
                      width: double.infinity,
                      height: 10,
                      color: SsColors.of(context).selected,
                    ),
                  ],
                ),
              ),
            ),
            error: (e, _) => SsCard(child: Text(_errorText(e))),
            data: (info) => _InviteCard(
              info: info,
              controller: _code,
              busy: _busy,
              onRedeem: _redeem,
            ),
          ),
        ],
      ),
    );
  }
}

class _LevelCard extends StatelessWidget {
  const _LevelCard({required this.progress});

  final ProgressInfo progress;

  @override
  Widget build(BuildContext context) {
    final p = progress;
    return SsCard(
      title: 'سطح ${toPersianDigits('${p.level}')}',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          LinearProgressIndicator(
            value: p.levelFraction,
            minHeight: 10,
            color: SsColors.of(context).primary,
            backgroundColor: SsColors.of(context).selected,
          ),
          const SizedBox(height: 8),
          Text(
            '${toPersianDigits('${p.xp}')} امتیاز از '
            '${toPersianDigits('${p.nextLevelXp}')} برای سطح بعد',
          ),
          Text(
            'هفته‌های پیاپی دارای جلسه: ${toPersianDigits('${p.streakWeeks}')}',
          ),
          if (p.giftLimitHours > 0)
            Text(
              'هدیهٔ نشان‌های این ماه: ${formatHours(p.giftLeftHours)} از '
              '${formatHours(p.giftLimitHours)} ساعت باقی مانده',
            )
          else
            const Text(
              'هدیهٔ نشان‌ها فعلاً خاموش است؛ نشان‌ها همچنان ثبت می‌شوند.',
            ),
        ],
      ),
    );
  }
}

class _BadgeTile extends StatelessWidget {
  const _BadgeTile({required this.badge});

  final BadgeInfo badge;

  @override
  Widget build(BuildContext context) {
    return SsCard(
      selected: badge.earned,
      title: badge.title,
      trailing: Icon(
        badge.earned ? Icons.emoji_events : Icons.lock_outline,
        color: badge.earned
            ? SsColors.of(context).primary
            : SsColors.of(context).neutral,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(badge.description),
          if (badge.rewardTokens > 0)
            Text(
              badge.earned
                  ? 'هدیه: ${toPersianDigits('${badge.rewardTokens}')} توکن'
                  : 'با گرفتن این نشان ${toPersianDigits('${badge.rewardTokens}')} توکن هدیه می‌گیرید',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          if (badge.rewardSkipped)
            Text(
              'سقف هدیهٔ این ماه پر بود؛ نشان ثبت شد ولی هدیهٔ کامل به آن اضافه نشد.',
              style: Theme.of(context).textTheme.bodySmall?.copyWith(
                color: SsColors.of(context).danger,
              ),
            ),
          if (!badge.active)
            Text(
              'این نشان دیگر برای کاربران جدید فعال نیست.',
              style: Theme.of(context).textTheme.bodySmall,
            ),
          if (!badge.earned)
            Text(
              '${toPersianDigits('${badge.current}')} از ${toPersianDigits('${badge.threshold}')}',
              style: Theme.of(context).textTheme.bodySmall,
            ),
        ],
      ),
    );
  }
}

class _InviteCard extends StatelessWidget {
  const _InviteCard({
    required this.info,
    required this.controller,
    required this.busy,
    required this.onRedeem,
  });

  final InviteInfo info;
  final TextEditingController controller;
  final bool busy;
  final VoidCallback onRedeem;

  @override
  Widget build(BuildContext context) {
    if (!info.enabled) {
      return const SsCard(child: Text('دعوت دوستان فعلاً فعال نیست.'));
    }
    return SsCard(
      title: 'کد دعوت شما',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: SelectableText(
                  info.code,
                  textDirection: TextDirection.ltr,
                  style: Theme.of(context).textTheme.titleLarge,
                ),
              ),
              IconButton(
                tooltip: 'کپی',
                icon: const Icon(Icons.copy),
                onPressed: () async {
                  await Clipboard.setData(ClipboardData(text: info.code));
                  if (context.mounted) {
                    await SsToastHost.show(context, 'کد کپی شد.');
                  }
                },
              ),
              IconButton(
                tooltip: 'اشتراک‌گذاری',
                icon: const Icon(Icons.share),
                onPressed: () => SharePlus.instance.share(
                  ShareParams(
                    text:
                        'با کد ${info.code} در جلسه‌نگار ثبت‌نام کن و '
                        '${formatHours(info.rewardHours)} ساعت هدیه بگیر.',
                  ),
                ),
              ),
            ],
          ),
          Text(
            'هر دوستی که با این کد ثبت‌نام کند، شما و او '
            '${formatHours(info.rewardHours)} ساعت هدیه می‌گیرید. '
            'دوستان دعوت‌شده: ${toPersianDigits('${info.joined}')}',
          ),
          const Divider(height: 24),
          const Text('کد دعوت دوستتان را دارید؟ (تا یک هفته پس از ساخت حساب)'),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: controller,
                  textDirection: TextDirection.ltr,
                  textCapitalization: TextCapitalization.characters,
                  decoration: const InputDecoration(hintText: 'ABCD2345'),
                ),
              ),
              const SizedBox(width: 8),
              FilledButton(
                onPressed: busy ? null : onRedeem,
                child: const Text('ثبت'),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
