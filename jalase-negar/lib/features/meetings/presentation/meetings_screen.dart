import 'dart:async';

import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:shamsi_date/shamsi_date.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_toast.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/providers.dart';
import '../../../core/utils/format.dart';
import '../../account/application/account_providers.dart';
import '../../models/application/models_controller.dart';
import '../../plans/data/billing_models.dart';
import '../../recording/application/recorder_controller.dart';
import '../../settings/application/connection_controller.dart';
import '../../upload/upload_controller.dart';
import '../application/meeting_providers.dart';
import '../application/meeting_sync.dart';
import '../application/meetings_search_controller.dart';
import '../data/meeting.dart';
import '../data/meeting_repository.dart' show foldPersianLetters;
import 'jalali_date_picker.dart';
import 'send_meeting_action.dart';
import 'share_meeting_audio.dart';

bool _matchesQuery(Meeting m, String query, Set<String> textMatches) {
  if (query.trim().isEmpty) return true;
  final q = toPersianDigits(foldPersianLetters(query.trim()));
  return displayMeetingTitle(m.title).contains(q) ||
      formatJalaliDay(m.createdAt).contains(q) ||
      textMatches.contains(m.id);
}

bool _matchesDate(Meeting m, Jalali? date) {
  if (date == null) return true;
  final d = Jalali.fromDateTime(m.createdAt);
  return d.year == date.year && d.month == date.month && d.day == date.day;
}

class MeetingsScreen extends ConsumerStatefulWidget {
  const MeetingsScreen({super.key});

  @override
  ConsumerState<MeetingsScreen> createState() => _MeetingsScreenState();
}

class _MeetingsScreenState extends ConsumerState<MeetingsScreen> {
  // The transcript lookup follows the typing after a short pause.
  var _textQuery = '';
  Timer? _debounce;

  void _scheduleTextMatch(String query) {
    _debounce?.cancel();
    if (query.trim().isEmpty) {
      setState(() => _textQuery = '');
      return;
    }
    _debounce = Timer(const Duration(milliseconds: 250), () {
      if (mounted) setState(() => _textQuery = query);
    });
  }

  @override
  void dispose() {
    _debounce?.cancel();
    super.dispose();
  }

  /// Opens the "jump to date" calendar from a pinned date-group header and
  /// applies the pick as a filter on the list.
  Future<void> _pickDate(BuildContext context) async {
    final current = ref.read(meetingsSearchProvider).date;
    final picked = await showJalaliDatePicker(context, initial: current);
    if (picked == null || !mounted) return;
    ref.read(meetingsSearchProvider.notifier).setDate(picked);
  }

  Future<void> _refresh() async {
    final scopes = ref.read(meetingSyncScopesProvider);
    await Future.wait<void>([
      ref
          .refresh(meetingsProvider.future)
          .then<void>((_) {}, onError: (Object _) {}),
      for (final scope in scopes) _refreshScope(ref, scope),
    ]);
  }

  @override
  Widget build(BuildContext context) => Column(
    children: [
      const _MeetingSyncStatus(),
      Expanded(child: _buildList(context)),
    ],
  );

  Widget _buildList(BuildContext context) {
    final hidden = ref.watch(pendingDeletesProvider);
    // The search box lives in the shell's header, not on this screen.
    final search = ref.watch(meetingsSearchProvider);
    ref.listen(
      meetingsSearchProvider.select((s) => s.query),
      (_, next) => _scheduleTextMatch(next),
    );
    // Search results follow list changes (a finished transcription or an
    // edit), refreshed after the frame so no provider is invalidated mid-build.
    ref.listen(meetingsProvider, (_, _) {
      Future.microtask(() {
        if (mounted) ref.invalidate(transcriptMatchesProvider);
      });
    });
    // Narrow watches: reloading the list (status polling, upload ticks) must
    // not rebuild or flash the screen. It only rebuilds when the set/order of
    // visible meetings changes; each tile then updates itself.
    final textMatches =
        ref.watch(transcriptMatchesProvider(_textQuery)).value ??
        const <String>{};
    final idsKey = ref.watch(
      visibleMeetingsProvider.select(
        (a) => a.value
            ?.where(
              (m) =>
                  !hidden.contains(m.id) &&
                  search.filter.accepts(m) &&
                  _matchesQuery(m, search.query, textMatches) &&
                  _matchesDate(m, search.date),
            )
            .map((m) => m.id)
            .join(','),
      ),
    );
    final total = ref.watch(
      visibleMeetingsProvider.select(
        (a) => a.value?.where((m) => !hidden.contains(m.id)).length,
      ),
    );
    final failed = ref.watch(
      visibleMeetingsProvider.select((a) => a.hasError && !a.hasValue),
    );
    if (failed) {
      return SsEmptyState(
        title: 'بارگذاری فهرست جلسه‌ها ناموفق بود',
        hint:
            'دوباره تلاش کنید. اگر خطا تکرار شد، برنامه را ببندید و باز کنید. '
            '(JN-MTG-0001)',
        action: FilledButton.icon(
          onPressed: () => ref.invalidate(meetingRepositoryProvider),
          icon: const Icon(Icons.refresh, size: 18),
          label: const Text('تلاش مجدد'),
        ),
      );
    }
    if (idsKey == null || total == null) return const _SkeletonList();
    if (total == 0) {
      // Keep the plan strip and the sign-in/credit notices visible on a fresh
      // account: the empty state used to replace the whole scroll view.
      // Until the transcription models are installed, recording would only
      // produce audio without any transcript, so the primary action points at
      // the models page instead of the record screen.
      final modelsState = ref.watch(modelsControllerProvider);
      final canRecord = modelsState.ready;
      final syncing = ref
          .watch(meetingSyncScopesProvider)
          .any((scope) => ref.watch(meetingSyncProvider(scope)).isLoading);
      return RefreshIndicator(
        onRefresh: _refresh,
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          children: [
            const _Header(),
            const SizedBox(height: 24),
            if (!syncing)
              SsEmptyState(
                title: 'هنوز جلسه‌ای ضبط نشده است',
                hint: canRecord
                    ? 'اولین جلسهٔ خود را ضبط کنید تا متن آن اینجا ظاهر شود'
                    : 'برای رونویسی فارسی روی گوشی، ابتدا مدل‌های رونویسی را نصب کنید.',
                action: canRecord
                    ? FilledButton.icon(
                        onPressed: () => context.push('/record'),
                        icon: const Icon(Icons.mic_none, size: 18),
                        label: const Text('ضبط اولین جلسه'),
                      )
                    : FilledButton.icon(
                        onPressed: () => context.push('/models'),
                        icon: const Icon(Icons.download_outlined, size: 18),
                        label: const Text('نصب مدل‌های رونویسی'),
                      ),
              ),
          ],
        ),
      );
    }

    final ids = idsKey.isEmpty ? const <String>[] : idsKey.split(',');
    final byId = {
      for (final m
          in ref.read(visibleMeetingsProvider).value ?? const <Meeting>[])
        m.id: m,
    };
    final now = DateTime.now();
    final groups = <(String, List<String>)>[];
    for (final id in ids) {
      final meeting = byId[id];
      if (meeting == null) continue;
      final label = meetingGroupLabel(meeting.createdAt, now);
      if (groups.isNotEmpty && groups.last.$1 == label) {
        groups.last.$2.add(id);
      } else {
        groups.add((label, [id]));
      }
    }

    return RefreshIndicator(
      onRefresh: _refresh,
      child: CustomScrollView(
        physics: const AlwaysScrollableScrollPhysics(),
        slivers: [
          const SliverToBoxAdapter(child: _Header(key: ValueKey('header'))),
          const SliverToBoxAdapter(child: _ModelsPromptCard()),
          if (ids.isEmpty)
            SliverFillRemaining(
              hasScrollBody: false,
              child: _NoResults(
                onClear: () =>
                    ref.read(meetingsSearchProvider.notifier).clear(),
              ),
            )
          else
            for (final (index, (label, groupIds)) in groups.indexed)
              SliverMainAxisGroup(
                key: ValueKey(label),
                slivers: [
                  // The first group's date is obvious from context, so its
                  // header is skipped; later groups still show one.
                  if (index != 0)
                    SliverPersistentHeader(
                      pinned: true,
                      delegate: _GroupHeaderDelegate(
                        label,
                        groupIds.length,
                        onTap: () => _pickDate(context),
                      ),
                    ),
                  SliverPadding(
                    // Without its own header above, the first group needs
                    // the same standard top gap other sections use instead
                    // of the header's left-over 2px.
                    padding: EdgeInsets.fromLTRB(
                      12,
                      index == 0 ? 10 : 2,
                      12,
                      4,
                    ),
                    sliver: SliverList.builder(
                      itemCount: groupIds.length,
                      findChildIndexCallback: (key) {
                        if (key is! ValueKey<String>) return null;
                        final i = groupIds.indexOf(key.value);
                        return i < 0 ? null : i;
                      },
                      itemBuilder: (context, i) => _MeetingTile(
                        key: ValueKey(groupIds[i]),
                        id: groupIds[i],
                      ),
                    ),
                  ),
                ],
              ),
          // The shell extends the body behind the bottom bar so the list shows
          // through the notch under the record button; leave room to scroll
          // the last card clear of the bar.
          SliverToBoxAdapter(
            child: SizedBox(height: MediaQuery.paddingOf(context).bottom + 12),
          ),
        ],
      ),
    );
  }
}

Future<void> _refreshScope(WidgetRef ref, MeetingSyncScope scope) async {
  final provider = meetingSyncProvider(scope);
  try {
    if (!ref.read(provider).isLoading) ref.invalidate(provider);
    await ref.read(provider.future);
  } catch (_) {
    // The status banner handles errors without hiding the available meetings.
  }
}

class _MeetingSyncStatus extends ConsumerWidget {
  const _MeetingSyncStatus();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final scopes = ref.watch(meetingSyncScopesProvider);
    return Column(
      children: [for (final scope in scopes) _WorkspaceSyncStatus(scope)],
    );
  }
}

class _WorkspaceSyncStatus extends ConsumerWidget {
  const _WorkspaceSyncStatus(this.scope);

  final MeetingSyncScope scope;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final sync = ref.watch(meetingSyncProvider(scope));
    final name = scope.workspace == kWorkspaceOrg ? 'سازمان' : 'حساب شخصی';
    if (sync.isLoading) {
      return Padding(
        padding: const EdgeInsets.fromLTRB(12, 8, 12, 4),
        child: Semantics(
          liveRegion: true,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text('در حال همگام‌سازی جلسات $name…'),
              const SizedBox(height: 4),
              const LinearProgressIndicator(),
            ],
          ),
        ),
      );
    }
    if (!sync.hasError) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 12),
      child: Row(
        children: [
          Expanded(
            child: Semantics(
              liveRegion: true,
              child: Text(
                'همگام‌سازی جلسات $name کامل نشد. اینترنت و اتصال حساب را بررسی کنید. '
                '($meetingSyncErrorCode)',
              ),
            ),
          ),
          TextButton(
            onPressed: () => _refreshScope(ref, scope),
            child: const Text('تلاش مجدد'),
          ),
        ],
      ),
    );
  }
}

/// A meeting-card-styled prompt shown above the list, only while the
/// transcription models are not fully installed and activated.
class _ModelsPromptCard extends ConsumerWidget {
  const _ModelsPromptCard();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(modelsControllerProvider);
    if (state.loading || state.ready) return const SizedBox.shrink();
    final theme = Theme.of(context);
    final downloading = state.installingAll;
    final failed = state.hasFailure && !downloading;
    final percent = toPersianDigits('${(state.progress * 100).floor()}');

    return Padding(
      // Top padding so this card doesn't sit flush against the header above
      // it, matching its own bottom spacing before the meetings list.
      padding: const EdgeInsets.fromLTRB(12, 10, 12, 10),
      child: SsCard(
        ripple: true,
        elevated: true,
        onTap: () => context.push('/models'),
        child: Row(
          children: [
            Icon(Icons.download_outlined, color: SsColors.of(context).primary),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'نصب مدل‌های رونویسی',
                    style: theme.textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    downloading
                        ? 'در حال دانلود و نصب… $percent٪'
                        : failed
                        ? 'دانلود کامل نشد؛ برای ادامه دوباره بزنید.'
                        : 'برای رونویسی فارسی و تشخیص گوینده روی گوشی و '
                              'بدون اینترنت، مدل‌ها را دانلود و نصب کنید.',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: SsColors.of(context).ink.withValues(alpha: 0.8),
                    ),
                  ),
                  if (downloading) ...[
                    const SizedBox(height: 8),
                    LinearProgressIndicator(value: state.progress),
                  ],
                ],
              ),
            ),
            Icon(Icons.chevron_right, color: SsColors.of(context).neutral),
          ],
        ),
      ),
    );
  }
}

class _GroupHeaderDelegate extends SliverPersistentHeaderDelegate {
  const _GroupHeaderDelegate(this.label, this.count, {required this.onTap});

  final String label;
  final int count;
  final VoidCallback onTap;

  @override
  double get minExtent => 38;

  @override
  double get maxExtent => 38;

  @override
  Widget build(
    BuildContext context,
    double shrinkOffset,
    bool overlapsContent,
  ) {
    final theme = Theme.of(context);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      alignment: Alignment.center,
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          borderRadius: BorderRadius.circular(999),
          onTap: onTap,
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
            decoration: BoxDecoration(
              color: SsColors.of(context).canvas,
              border: Border.all(
                color: SsColors.of(context).neutral.withValues(alpha: 0.5),
              ),
              borderRadius: BorderRadius.circular(999),
            ),
            child: Text(
              label,
              style: theme.textTheme.labelLarge?.copyWith(
                color: SsColors.of(context).primaryDark,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        ),
      ),
    );
  }

  @override
  bool shouldRebuild(_GroupHeaderDelegate old) =>
      old.label != label || old.count != count;
}

class _NoResults extends StatelessWidget {
  const _NoResults({required this.onClear});

  final VoidCallback onClear;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.all(32),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(Icons.search_off, size: 44, color: SsColors.of(context).accent),
          const SizedBox(height: 12),
          Text('جلسه‌ای پیدا نشد', style: theme.textTheme.titleMedium),
          const SizedBox(height: 4),
          Text(
            'عبارت جست‌وجو یا فیلتر را تغییر دهید',
            style: theme.textTheme.bodySmall,
          ),
          const SizedBox(height: 12),
          TextButton(onPressed: onClear, child: const Text('پاک کردن فیلترها')),
        ],
      ),
    );
  }
}

class _Header extends ConsumerWidget {
  const _Header({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final needsReconnect = ref.watch(
      uploadQueueProvider.select((s) => s.needsReconnect),
    );
    final orgNeedsReconnect = ref.watch(
      uploadQueueProvider.select((s) => s.orgNeedsReconnect),
    );
    final creditExhausted = ref.watch(
      uploadQueueProvider.select((s) => s.creditExhausted),
    );
    final personal = ref.watch(
      connectionControllerProvider.select(
        (a) => a.value?.connection?.personal ?? false,
      ),
    );
    final date = ref.watch(meetingsSearchProvider.select((s) => s.date));
    // Only once the connection state has loaded, so a fresh start does not
    // flash the sign-in notice before the saved account is read.
    final signedOut = ref.watch(
      connectionControllerProvider.select(
        (a) => a.hasValue && a.value?.connection == null,
      ),
    );
    if (signedOut) {
      // Same 12px gutters as the meeting cards; no extra gap before the list.
      return const Padding(
        padding: EdgeInsets.fromLTRB(12, 12, 12, 0),
        child: _SignInNotice(),
      );
    }
    final usage = personal ? ref.watch(usageProvider).value : null;
    final subscription = personal
        ? ref.watch(subscriptionProvider).value
        : null;
    // The plan does not renew by itself: warn before it ends, and again in the
    // grace window when new processing is already blocked.
    final renewSoon =
        subscription != null &&
        !subscription.missing &&
        !subscription.perpetual &&
        !subscription.cancelAtPeriodEnd &&
        (subscription.inGrace ||
            (subscription.periodEnd != null &&
                subscription.periodEnd!.difference(DateTime.now()) <=
                    const Duration(days: 5)));
    String? notice;
    String? actionLabel;
    String? actionRoute;
    if (needsReconnect) {
      if (personal) {
        notice =
            'نشست این دستگاه معتبر نیست؛ دوباره با شمارهٔ موبایل وارد شوید.';
        actionLabel = 'ورود دوباره';
        actionRoute = '/login';
      } else {
        notice = 'توکن ابطال شده است؛ از «تنظیمات» دوباره به صداسنج متصل شوید.';
        actionLabel = 'تنظیمات';
        actionRoute = '/settings';
      }
    } else if (orgNeedsReconnect) {
      notice =
          'اتصال به سازمان قطع شده است؛ از تنظیمات دوباره متصل شوید یا جلسه‌ها را به حساب خودتان بفرستید.';
      actionLabel = 'تنظیمات';
      actionRoute = '/settings?tab=org';
    } else if (creditExhausted) {
      if (personal) {
        notice =
            'ساعت پلن تمام شده است؛ از «پلن و مصرف» ساعت بخرید تا ارسال ادامه یابد.';
        actionLabel = 'پلن و مصرف';
        actionRoute = '/plans';
      } else {
        notice =
            'اعتبار سازمان تمام شده است؛ در پنل صداسنج شارژ کنید تا ارسال ادامه یابد.';
      }
    }
    if (notice == null && date == null && usage == null && !renewSoon) {
      return const SizedBox.shrink();
    }
    return Padding(
      // The first strip starts 10px below the header and the list starts
      // 10px below the last strip; the header itself carries no bottom gap
      // so the first meeting card is not pushed further down than the rest.
      padding: const EdgeInsets.fromLTRB(12, 10, 12, 0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (renewSoon) ...[
            _RenewalNotice(subscription: subscription),
            if (usage != null || date != null || notice != null)
              const SizedBox(height: 10),
          ],
          if (usage != null) ...[
            _CreditStrip(usage: usage),
            if (date != null || notice != null) const SizedBox(height: 10),
          ],
          if (date != null) ...[
            _DateFilterChip(date),
            if (notice != null) const SizedBox(height: 10),
          ],
          if (notice != null)
            _QueueNotice(
              notice,
              actionLabel: actionLabel,
              onAction: actionRoute == null
                  ? null
                  : () {
                      final route = actionRoute;
                      if (route != null) context.push(route);
                    },
            ),
        ],
      ),
    );
  }
}

/// The plan has no automatic renewal, so the last days are announced here
/// instead of letting the account stop without a word.
class _RenewalNotice extends StatelessWidget {
  const _RenewalNotice({required this.subscription});

  final SubscriptionInfo subscription;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    final remaining = subscription.periodEnd?.difference(DateTime.now());
    final days = remaining == null ? 0 : (remaining.inSeconds / 86400).ceil();
    final text = subscription.inGrace
        ? 'دورهٔ پلن تمام شده است؛ برای ادامه، آن را تمدید کنید.'
        : days <= 0
        ? 'دورهٔ پلن تمام شده است؛ برای ادامه، آن را تمدید کنید.'
        : days == 1
        ? 'کمتر از یک روز تا پایان دورهٔ پلن مانده است؛ تمدید خودکار ندارد.'
        : 'دورهٔ پلن تا ${toPersianDigits('$days')} روز دیگر تمام می‌شود؛ تمدید خودکار ندارد.';
    return Material(
      color: Colors.transparent,
      child: InkWell(
        borderRadius: BorderRadius.zero,
        onTap: () => context.push('/plans'),
        child: Ink(
          // Same padding and gaps as [_CreditStrip]: the two strips sit one
          // above the other and must read as one family.
          padding: const EdgeInsetsDirectional.only(
            start: 12,
            end: 8,
            top: 9,
            bottom: 9,
          ),
          decoration: BoxDecoration(
            color: colors.warning.withValues(alpha: 0.08),
            borderRadius: BorderRadius.zero,
            border: Border.all(color: colors.warning.withValues(alpha: 0.45)),
          ),
          child: Row(
            children: [
              Icon(Icons.event_repeat, size: 18, color: colors.warning),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  text,
                  style: theme.textTheme.bodySmall?.copyWith(color: colors.ink),
                ),
              ),
              const SizedBox(width: 8),
              Text(
                'تمدید',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: colors.warning,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(width: 2),
              Icon(Icons.chevron_right, size: 18, color: colors.warning),
            ],
          ),
        ),
      ),
    );
  }
}

/// One line of plan context above the list: how much processing time is left
/// and a way to top up. Hidden for organizations and signed-out devices.
class _CreditStrip extends StatelessWidget {
  const _CreditStrip({required this.usage});

  final UsageInfo usage;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    final fraction = usage.planHours <= 0
        ? (usage.exhausted ? 0.0 : 1.0)
        : usage.totalRemainingHours / usage.planHours;
    final low = !usage.unlimited && fraction <= 0.2;
    final tone = usage.exhausted
        ? colors.danger
        : low
        ? colors.warning
        : colors.primary;
    final label = usage.unlimited
        ? 'اعتبار نامحدود'
        : usage.exhausted
        ? 'اعتبار تمام شده'
        : '${formatHours(usage.totalRemainingHours)} ساعت اعتبار';
    return Material(
      color: Colors.transparent,
      child: InkWell(
        borderRadius: BorderRadius.zero,
        onTap: () => context.push('/plans'),
        child: Ink(
          // The chevron glyph keeps its own side bearings, so the end padding
          // is a little tighter than the start for an even optical gap.
          padding: const EdgeInsetsDirectional.only(
            start: 12,
            end: 8,
            top: 9,
            bottom: 9,
          ),
          decoration: BoxDecoration(
            color: tone.withValues(alpha: 0.06),
            borderRadius: BorderRadius.zero,
            border: Border.all(color: tone.withValues(alpha: 0.35)),
          ),
          child: Row(
            children: [
              Icon(Icons.bolt_outlined, size: 18, color: tone),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  label,
                  style: theme.textTheme.bodyMedium?.copyWith(
                    color: tone,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Text(
                usage.exhausted || low ? 'خرید ساعت' : 'مدیریت',
                style: theme.textTheme.bodySmall?.copyWith(color: tone),
              ),
              const SizedBox(width: 2),
              // chevron_right mirrors to point left in RTL, the way "forward"
              // reads in this app; chevron_left would deliberately overrule
              // that and point the other way.
              Icon(Icons.chevron_right, size: 18, color: tone),
            ],
          ),
        ),
      ),
    );
  }
}

/// Shows the active "jump to date" filter, with a way to clear it back to
/// the full list.
class _DateFilterChip extends ConsumerWidget {
  const _DateFilterChip(this.date);

  final Jalali date;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final theme = Theme.of(context);
    final f = date.formatter;
    final label = toPersianDigits('${f.d} ${f.mN} ${f.yyyy}');
    return Align(
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
        decoration: BoxDecoration(
          color: SsColors.of(context).selected,
          borderRadius: BorderRadius.circular(999),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              Icons.event,
              size: 14,
              color: SsColors.of(context).primaryDark,
            ),
            const SizedBox(width: 6),
            Text(
              label,
              style: theme.textTheme.labelSmall?.copyWith(
                color: SsColors.of(context).primaryDark,
                fontWeight: FontWeight.w600,
              ),
            ),
            const SizedBox(width: 6),
            InkWell(
              onTap: () =>
                  ref.read(meetingsSearchProvider.notifier).clearDate(),
              customBorder: const CircleBorder(),
              child: Padding(
                padding: EdgeInsets.all(2),
                child: Icon(
                  Icons.close,
                  size: 14,
                  color: SsColors.of(context).primaryDark,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _QueueNotice extends StatelessWidget {
  const _QueueNotice(this.text, {this.actionLabel, this.onAction});

  final String text;
  final String? actionLabel;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: scheme.errorContainer),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(Icons.info_outline, size: 18, color: scheme.error),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              text,
              style: Theme.of(
                context,
              ).textTheme.bodySmall?.copyWith(color: scheme.error),
            ),
          ),
          if (actionLabel != null && onAction != null)
            TextButton(
              onPressed: onAction,
              style: TextButton.styleFrom(foregroundColor: scheme.error),
              child: Text(actionLabel!),
            ),
        ],
      ),
    );
  }
}

/// Shown to a signed-out user at the top of the sessions tab: the red
/// diamond mic from the record button, the sign-in text, and a «ورود» button.
class _SignInNotice extends StatefulWidget {
  const _SignInNotice();

  @override
  State<_SignInNotice> createState() => _SignInNoticeState();
}

class _SignInNoticeState extends State<_SignInNotice> {
  final _link = TapGestureRecognizer();

  @override
  void initState() {
    super.initState();
    _link.onTap = () => showAccountAccessChoices(context);
  }

  @override
  void dispose() {
    _link.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final red = SsColors.of(context).danger;
    return SsCard(
      padding: const EdgeInsets.all(16),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          // The AI sparkle, drawn in the danger red on its own, no badge.
          Icon(Icons.auto_awesome, size: 28, color: red),
          const SizedBox(width: 12),
          Expanded(
            child: Text.rich(
              TextSpan(
                style: theme.textTheme.bodyMedium,
                children: [
                  const TextSpan(
                    text: 'برای استفاده از امکانات پردازش جلسات، لطفا ',
                  ),
                  TextSpan(
                    text: 'وارد حساب شوید یا به سازمان متصل شوید',
                    recognizer: _link,
                    style: TextStyle(
                      color: red,
                      fontWeight: FontWeight.w700,
                      decoration: TextDecoration.underline,
                      decorationColor: red,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _MeetingTile extends ConsumerWidget {
  const _MeetingTile({super.key, required this.id});

  final String id;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final theme = Theme.of(context);
    // Rebuilds only when this meeting itself changed (Meeting has value ==).
    final stored = ref.watch(
      visibleMeetingsProvider.select(
        (a) => a.value?.where((m) => m.id == id).firstOrNull,
      ),
    );
    if (stored == null) return const SizedBox.shrink();
    // "Recording" is only true while the recorder is open on this meeting;
    // a stale row must read as recorded, never as a live capture.
    final capturing = ref.watch(
      recorderControllerProvider.select((s) => s.status != RecorderStatus.idle),
    );
    final meeting = capturing ? stored : stored.asClosedRecording();
    final cloud = id.startsWith('cloud-');
    final preview = cloud
        ? ''
        : ref.watch(meetingPreviewProvider(id).select((a) => a.value)) ?? '';
    final canSwipe =
        meeting.status != MeetingStatus.recording &&
        meeting.status != MeetingStatus.transcribing;
    final colors = SsColors.of(context);
    final card = Material(
      color: colors.canvas,
      shape: Border(bottom: BorderSide(color: colors.line)),
      child: InkWell(
        onTap: () => context.push('/meeting/${meeting.id}'),
        splashFactory: InkRipple.splashFactory,
        splashColor: colors.primary.withValues(alpha: 0.08),
        highlightColor: colors.primary.withValues(alpha: 0.04),
        child: Stack(
          children: [
            Positioned.fill(
              child: Align(
                alignment: AlignmentDirectional.bottomEnd,
                child: _MeetingWatermark(
                  cloud: cloud,
                  recording: meeting.status == MeetingStatus.recording,
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsetsDirectional.fromSTEB(16, 10, 4, 12),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: 4),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Hero(
                            tag: 'meeting-title-${meeting.id}',
                            child: Material(
                              type: MaterialType.transparency,
                              child: Text(
                                displayMeetingTitle(meeting.title),
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: theme.textTheme.titleMedium?.copyWith(
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                          ),
                          if (preview.isNotEmpty) ...[
                            const SizedBox(height: 4),
                            _MeetingTranscriptPreview(preview),
                          ],
                          const SizedBox(height: 7),
                          Row(
                            children: [
                              Flexible(
                                child: _Meta(
                                  Icons.calendar_today_outlined,
                                  '${formatJalaliDay(meeting.createdAt)}  ·  '
                                  '${formatClock(meeting.createdAt)}',
                                ),
                              ),
                              const SizedBox(width: 10),
                              Flexible(
                                child: _Meta(
                                  Icons.timer_outlined,
                                  formatDuration(meeting.duration),
                                ),
                              ),
                            ],
                          ),
                          if (meeting.status != MeetingStatus.complete) ...[
                            const SizedBox(height: 10),
                            _StatusArea(meeting: meeting),
                          ],
                        ],
                      ),
                    ),
                  ),
                  SizedBox.square(
                    dimension: 48,
                    child: cloud
                        ? Tooltip(
                            message: meeting.workspace == kWorkspaceOrg
                                ? 'جلسهٔ سازمان در صداسنج'
                                : 'جلسهٔ حساب شخصی در صداسنج',
                            child: const Icon(
                              Icons.arrow_forward_ios,
                              size: 13,
                            ),
                          )
                        : _menu(context, ref, meeting, preview),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );

    return cloud
        ? card
        : canSwipe
        ? Dismissible(
            key: ValueKey('dismiss-${meeting.id}'),
            // Swipe one way to rename (the card stays), the other to delete.
            direction: DismissDirection.horizontal,
            background: const _SwipeBackground.rename(),
            secondaryBackground: const _SwipeBackground.delete(),
            confirmDismiss: (direction) async {
              if (direction != DismissDirection.startToEnd) return true;
              await _rename(context, ref, meeting);
              return false;
            },
            onDismissed: (_) => _deleteWithUndo(context, meeting),
            child: card,
          )
        : Dismissible(
            key: ValueKey('rename-${meeting.id}'),
            direction: DismissDirection.startToEnd,
            background: const _SwipeBackground.rename(),
            confirmDismiss: (_) async {
              await _rename(context, ref, meeting);
              return false;
            },
            child: card,
          );
  }

  /// Hides the tile now and deletes for real once the undo toast closes
  /// without "restore", so a swipe never loses audio instantly.
  Future<void> _deleteWithUndo(BuildContext context, Meeting meeting) async {
    // The tile is gone after the swipe; keep what outlives it.
    final container = ProviderScope.containerOf(context);
    final pending = container.read(pendingDeletesProvider.notifier);
    final actions = container.read(meetingActionsProvider(meeting.id));
    pending.hide(meeting.id);
    final result = await SsToastHost.show(
      context,
      'جلسه حذف شد',
      actionLabel: 'بازگردانی',
      duration: const Duration(seconds: 5),
      queue: SsToastQueue.clear,
    );
    if (!actions.ref.mounted) return;
    try {
      if (result == SsToastResult.dismissed) await actions.deleteMeeting();
    } finally {
      if (actions.ref.mounted) pending.restore(meeting.id);
    }
  }

  Widget _menu(
    BuildContext context,
    WidgetRef ref,
    Meeting meeting,
    String preview,
  ) {
    TextStyle? style(Color? color) =>
        Theme.of(context).textTheme.labelMedium?.copyWith(color: color);
    PopupMenuItem<String> item(
      String value,
      IconData icon,
      String label, {
      Color? color,
      bool enabled = true,
    }) => PopupMenuItem(
      value: value,
      enabled: enabled,
      height: 40,
      padding: const EdgeInsets.symmetric(horizontal: 14),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 18, color: color ?? SsColors.of(context).ink),
          const SizedBox(width: 10),
          Flexible(child: Text(label, style: style(color))),
        ],
      ),
    );

    return PopupMenuButton<String>(
      icon: Icon(Icons.more_vert, color: SsColors.of(context).neutral),
      tooltip: 'گزینه‌ها',
      shape: RoundedRectangleBorder(
        side: BorderSide(color: SsColors.of(context).line),
      ),
      position: PopupMenuPosition.under,
      onSelected: (value) => switch (value) {
        'rename' => _rename(context, ref, meeting),
        'send' =>
          canSendMeetingText(meeting, hasText: preview.isNotEmpty)
              ? sendMeetingToSedasanj(context, ref, meeting.id)
              : SsToastHost.show(
                  context,
                  'ارسال در وضعیت فعلی جلسه ممکن نیست؛ ابتدا از آماده بودن متن و پایان پردازش مطمئن شوید.',
                ),
        'share' => shareMeetingAudio(context, meeting),
        _ => _confirmDelete(context, ref, meeting),
      },
      itemBuilder: (context) => [
        item('rename', Icons.edit_outlined, 'تغییر نام'),
        item('send', Icons.cloud_upload_outlined, 'ارسال به صداسنج'),
        item('share', Icons.ios_share, 'اشتراک‌گذاری فایل صوتی'),
        item(
          'delete',
          Icons.delete_outline,
          'حذف جلسه',
          color: SsColors.of(context).danger,
        ),
      ],
    );
  }

  Future<void> _rename(
    BuildContext context,
    WidgetRef ref,
    Meeting meeting,
  ) async {
    final title = await showDialog<String>(
      context: context,
      builder: (context) =>
          _RenameDialog(initial: displayMeetingTitle(meeting.title)),
    );
    if (title == null) return;
    await ref.read(meetingActionsProvider(meeting.id)).renameMeeting(title);
  }

  Future<void> _confirmDelete(
    BuildContext context,
    WidgetRef ref,
    Meeting meeting,
  ) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('حذف جلسه'),
        content: Text(
          '«${displayMeetingTitle(meeting.title)}» به همراه فایل صوتی، متن و '
          'صورت‌جلسه از این گوشی حذف شود؟'
          '${switch (meeting.workspace) {
            kWorkspacePrimary => ' نسخهٔ سرور هم حذف می‌شود.',
            kWorkspaceLocal => ' این جلسه ارسال نشده بود.',
            _ => ' نسخهٔ سازمان در پنل می‌ماند.',
          }}',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('انصراف'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('حذف'),
          ),
        ],
      ),
    );
    if (confirmed == true) {
      await ref.read(meetingActionsProvider(meeting.id)).deleteMeeting();
    }
  }
}

class _RenameDialog extends StatefulWidget {
  const _RenameDialog({required this.initial});

  final String initial;

  @override
  State<_RenameDialog> createState() => _RenameDialogState();
}

class _RenameDialogState extends State<_RenameDialog> {
  late final _controller = TextEditingController(text: widget.initial);

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('تغییر نام جلسه'),
      content: TextField(
        controller: _controller,
        autofocus: true,
        maxLength: 80,
        textInputAction: TextInputAction.done,
        onSubmitted: (v) => Navigator.pop(context, v),
        decoration: const InputDecoration(hintText: 'عنوان جلسه'),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('انصراف'),
        ),
        FilledButton(
          onPressed: () => Navigator.pop(context, _controller.text),
          child: const Text('ذخیره'),
        ),
      ],
    );
  }
}

class _SwipeBackground extends StatelessWidget {
  const _SwipeBackground.rename()
    : _rename = true,
      icon = Icons.edit_outlined,
      label = 'تغییر نام',
      alignment = AlignmentDirectional.centerStart;

  const _SwipeBackground.delete()
    : _rename = false,
      icon = Icons.delete_outline,
      label = 'حذف',
      alignment = AlignmentDirectional.centerEnd;

  final bool _rename;
  final IconData icon;
  final String label;
  final AlignmentDirectional alignment;

  @override
  Widget build(BuildContext context) {
    final color = _rename
        ? SsColors.of(context).primary
        : SsColors.of(context).danger;
    return Container(
      color: color,
      padding: const EdgeInsets.symmetric(horizontal: 22),
      alignment: alignment,
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, color: Colors.white),
          const SizedBox(width: 8),
          Text(
            label,
            style: const TextStyle(
              fontFamily: 'YekanBakh',
              color: Colors.white,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }
}

/// Bottom area of a tile that is not complete: progress while the pipeline is
/// running, an error message for failures, otherwise a plain status badge.
class _StatusArea extends ConsumerWidget {
  const _StatusArea({required this.meeting});

  final Meeting meeting;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final status = meeting.status;
    if (status == MeetingStatus.failed) {
      return _FailedPanel(meeting: meeting);
    }
    if (meeting.analyzingSpeakers &&
        (status == MeetingStatus.recorded ||
            status == MeetingStatus.transcribed)) {
      final progress = ref.watch(speakerProgressProvider)[meeting.id] ?? 0;
      return _BusyLine(
        'در حال استخراج گوینده‌ها (${toPersianDigits("$progress")}٪)',
      );
    }
    if (status == MeetingStatus.uploading) {
      return const _BusyLine('در حال ارسال به صداسنج');
    }
    if (status == MeetingStatus.processing) {
      return const _BusyLine('در حال پردازش در صداسنج');
    }
    return Align(
      alignment: AlignmentDirectional.centerStart,
      child: SsBadge(
        _statusLabel(status),
        color: status == MeetingStatus.recording
            ? SsColors.of(context).danger
            : SsColors.of(context).neutral,
        icon: _statusIcon(status),
      ),
    );
  }

  static IconData _statusIcon(MeetingStatus status) => switch (status) {
    MeetingStatus.recording => Icons.fiber_manual_record,
    MeetingStatus.recorded => Icons.audiotrack,
    MeetingStatus.transcribed => Icons.notes,
    MeetingStatus.uploaded => Icons.cloud_done_outlined,
    _ => Icons.circle_outlined,
  };

  static String _statusLabel(MeetingStatus status) => switch (status) {
    MeetingStatus.recording => 'در حال ضبط',
    MeetingStatus.recorded => 'ضبط‌شده',
    MeetingStatus.transcribed => 'رونویسی‌شده',
    MeetingStatus.uploaded => 'ارسال‌شده',
    _ => '',
  };
}

/// The app's own loading mark with one line of text; no bar, no background.
class _BusyLine extends StatelessWidget {
  const _BusyLine(this.label);

  final String label;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        const SsProcessingMark(size: 14),
        const SizedBox(width: 8),
        Expanded(
          child: Text(
            label,
            style: Theme.of(context).textTheme.labelMedium?.copyWith(
              color: SsColors.of(context).primaryDark,
            ),
          ),
        ),
      ],
    );
  }
}

class _FailedPanel extends StatelessWidget {
  const _FailedPanel({required this.meeting});

  final Meeting meeting;

  @override
  Widget build(BuildContext context) {
    final error = meeting.error;
    // Stored errors may be raw exceptions; only show human (Persian) text.
    final message = error != null && RegExp(r'[؀-ۿ]').hasMatch(error)
        ? error.replaceFirst(
            'پردازش جلسه در صداسنج ناموفق بود؛',
            'پردازش ناموفق بود؛',
          )
        : 'پردازش ناموفق بود؛ جزئیات جلسه را باز کنید.';
    final theme = Theme.of(context);
    return Row(
      children: [
        Icon(Icons.error_outline, size: 14, color: SsColors.of(context).danger),
        const SizedBox(width: 6),
        Expanded(child: Text(message, style: theme.textTheme.labelSmall)),
      ],
    );
  }
}

class _MeetingTranscriptPreview extends StatelessWidget {
  const _MeetingTranscriptPreview(this.preview);

  final String preview;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.only(top: 3),
          child: Icon(Icons.notes_outlined, size: 14, color: colors.accent),
        ),
        const SizedBox(width: 5),
        Expanded(
          child: Text(
            toPersianDigits(preview),
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
              fontSize: 13,
              height: 1.65,
              color: colors.ink.withValues(alpha: 0.8),
            ),
          ),
        ),
      ],
    );
  }
}

class _MeetingWatermark extends StatelessWidget {
  const _MeetingWatermark({required this.cloud, required this.recording});

  final bool cloud;
  final bool recording;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    return IgnorePointer(
      child: ExcludeSemantics(
        child: CustomPaint(
          size: const Size(128, 62),
          painter: _MeetingWatermarkPainter(
            accent: recording ? colors.danger : colors.accent,
            ink: recording ? colors.danger : colors.primary,
            cloud: cloud,
            direction: Directionality.of(context),
          ),
        ),
      ),
    );
  }
}

class _MeetingWatermarkPainter extends CustomPainter {
  const _MeetingWatermarkPainter({
    required this.accent,
    required this.ink,
    required this.cloud,
    required this.direction,
  });

  final Color accent;
  final Color ink;
  final bool cloud;
  final TextDirection direction;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.save();
    canvas.scale(size.width / 128, size.height / 62);
    if (direction == TextDirection.ltr) {
      canvas.translate(128, 0);
      canvas.scale(-1, 1);
    }

    final fade = LinearGradient(
      colors: [accent.withValues(alpha: 0.30), accent.withValues(alpha: 0)],
    ).createShader(const Rect.fromLTWH(0, 0, 104, 62));
    final rule = Paint()
      ..shader = fade
      ..strokeWidth = 1;
    canvas.drawLine(const Offset(0, 46), const Offset(86, 46), rule);
    canvas.drawLine(const Offset(0, 51), const Offset(104, 51), rule);
    canvas.drawLine(const Offset(0, 56), const Offset(70, 56), rule);

    final line = Paint()
      ..color = ink.withValues(alpha: 0.17)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.25
      ..strokeJoin = StrokeJoin.round
      ..strokeCap = StrokeCap.round;
    final motif = cloud
        ? (Path()
            ..moveTo(23, 48)
            ..cubicTo(16, 48, 16, 39, 23, 38)
            ..cubicTo(25, 30, 36, 31, 38, 39)
            ..cubicTo(45, 39, 45, 48, 38, 48)
            ..close())
        : (Path()
            ..moveTo(15, 44)
            ..lineTo(23, 44)
            ..lineTo(27, 38)
            ..lineTo(32, 52)
            ..lineTo(37, 33)
            ..lineTo(42, 44)
            ..lineTo(52, 44));
    canvas.translate(0, -15);
    canvas.drawPath(motif, line);
    canvas.restore();
  }

  @override
  bool shouldRepaint(_MeetingWatermarkPainter oldDelegate) =>
      oldDelegate.accent != accent ||
      oldDelegate.ink != ink ||
      oldDelegate.cloud != cloud ||
      oldDelegate.direction != direction;
}

/// Small icon + text pair for a tile's date / time line.
class _Meta extends StatelessWidget {
  const _Meta(this.icon, this.text);

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 14, color: SsColors.of(context).accent),
        const SizedBox(width: 5),
        Flexible(
          child: Text(
            text,
            overflow: TextOverflow.ellipsis,
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ),
      ],
    );
  }
}

/// Pulsing placeholder cards shown while the list first loads.
class _SkeletonList extends StatefulWidget {
  const _SkeletonList();

  @override
  State<_SkeletonList> createState() => _SkeletonListState();
}

class _SkeletonListState extends State<_SkeletonList>
    with SingleTickerProviderStateMixin {
  late final _c = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1100),
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.disableAnimationsOf(context)) {
      _c.stop();
    } else if (!_c.isAnimating) {
      _c.repeat(reverse: true);
    }
  }

  @override
  void dispose() {
    _c.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: 'در حال بارگذاری جلسه‌ها',
      child: ExcludeSemantics(
        child: ListView.builder(
          physics: const NeverScrollableScrollPhysics(),
          padding: const EdgeInsets.all(12),
          itemCount: 5,
          itemBuilder: (context, _) => FadeTransition(
            opacity: Tween(begin: 0.45, end: 1.0).animate(_c),
            child: Container(
              height: 104,
              margin: const EdgeInsets.only(bottom: 10),
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(
                color: SsColors.of(context).canvas,
                border: Border.all(color: SsColors.of(context).line),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _bar(150, 14),
                  const SizedBox(height: 10),
                  _bar(100, 10),
                  const SizedBox(height: 14),
                  _bar(double.infinity, 10),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _bar(double width, double height) => Container(
    width: width,
    height: height,
    decoration: BoxDecoration(color: SsColors.of(context).selected),
  );
}
