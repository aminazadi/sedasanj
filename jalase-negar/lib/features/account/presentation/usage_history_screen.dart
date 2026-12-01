import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/utils/format.dart';
import '../../plans/data/billing_models.dart';
import '../application/account_providers.dart';

/// How many hours of processing the account used on each day. The server
/// reports provider tokens; the hours are the same estimate the plans screen
/// shows, so the two screens never disagree.
class UsageHistoryScreen extends ConsumerStatefulWidget {
  const UsageHistoryScreen({super.key});

  @override
  ConsumerState<UsageHistoryScreen> createState() => _UsageHistoryScreenState();
}

class _UsageHistoryScreenState extends ConsumerState<UsageHistoryScreen> {
  var _days = 30;

  @override
  Widget build(BuildContext context) {
    final value = ref.watch(usageHistoryProvider(_days));
    return Scaffold(
      appBar: SsAppBar(title: const Text('تاریخچهٔ مصرف')),
      body: SafeArea(
        top: false,
        child: RefreshIndicator(
          onRefresh: () async => ref.invalidate(usageHistoryProvider(_days)),
          child: ListView(
            padding: EdgeInsets.fromLTRB(
              16,
              12,
              16,
              24 + MediaQuery.paddingOf(context).bottom,
            ),
            children: [
              _RangePicker(
                days: _days,
                onChanged: (value) => setState(() => _days = value),
              ),
              const SizedBox(height: 12),
              value.when(
                loading: () => Padding(
                  padding: const EdgeInsets.symmetric(vertical: 24),
                  child: SsSkeleton(
                    child: SsCard(
                      child: Column(
                        children: [
                          Container(
                            width: double.infinity,
                            height: 12,
                            color: SsColors.of(context).selected,
                          ),
                          SizedBox(height: 8),
                          Container(
                            width: double.infinity,
                            height: 8,
                            color: SsColors.of(context).selected,
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
                error: (error, _) => _ErrorCard(
                  onRetry: () => ref.invalidate(usageHistoryProvider(_days)),
                ),
                data: (history) => _HistoryBody(history: history),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _RangePicker extends StatelessWidget {
  const _RangePicker({required this.days, required this.onChanged});

  final int days;
  final ValueChanged<int> onChanged;

  @override
  Widget build(BuildContext context) {
    return SegmentedButton<int>(
      segments: const [
        ButtonSegment(value: 7, label: Text('۷ روز')),
        ButtonSegment(value: 30, label: Text('۳۰ روز')),
        ButtonSegment(value: 90, label: Text('۹۰ روز')),
      ],
      selected: {days},
      showSelectedIcon: false,
      onSelectionChanged: (value) => onChanged(value.first),
    );
  }
}

class _HistoryBody extends StatelessWidget {
  const _HistoryBody({required this.history});

  final UsageHistory history;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    if (history.totalTokens == 0) {
      return SsCard(
        child: Column(
          children: [
            Icon(Icons.insights_outlined, color: colors.neutral, size: 32),
            const SizedBox(height: 8),
            Text(
              'در این بازه مصرفی ثبت نشده است',
              style: theme.textTheme.titleMedium,
            ),
            const SizedBox(height: 4),
            Text(
              'وقتی جلسه‌ای پردازش شود یا سندی ساخته شود، مصرف همان روز اینجا '
              'می‌آید.',
              textAlign: TextAlign.center,
              style: theme.textTheme.bodySmall?.copyWith(color: colors.neutral),
            ),
            const SizedBox(height: 12),
            OutlinedButton(
              onPressed: () => context.push('/plans'),
              child: const Text('دیدن پلن‌ها'),
            ),
          ],
        ),
      );
    }
    final peak = history.peakTokens;
    // Newest first reads better in a list; the server sends oldest first.
    final days = history.items.reversed.toList();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SsCard(
          child: Row(
            children: [
              Expanded(
                child: _Figure(
                  label: 'جمع مصرف',
                  value: '${formatHours(history.totalHours)} ساعت',
                ),
              ),
              Container(width: 1, height: 36, color: colors.line),
              Expanded(
                child: _Figure(
                  label: 'توکن گزارش‌شده',
                  value: formatCount(history.totalTokens),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 8),
        Text(
          'هر ساعت پردازش حدود ${formatCount(history.tokensPerHour)} توکن است. '
          'روزها به وقت تهران شمرده می‌شوند.',
          style: theme.textTheme.bodySmall?.copyWith(color: colors.neutral),
        ),
        const SizedBox(height: 12),
        for (final day in days) ...[
          _DayRow(day: day, peak: peak),
          const SizedBox(height: 10),
        ],
      ],
    );
  }
}

class _Figure extends StatelessWidget {
  const _Figure({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      children: [
        Text(value, style: theme.textTheme.titleLarge),
        const SizedBox(height: 2),
        Text(
          label,
          style: theme.textTheme.bodySmall?.copyWith(
            color: SsColors.of(context).neutral,
          ),
        ),
      ],
    );
  }
}

class _DayRow extends StatelessWidget {
  const _DayRow({required this.day, required this.peak});

  final UsageDay day;
  final int peak;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    final date = day.date;
    final fraction = peak <= 0 ? 0.0 : (day.tokens / peak).clamp(0.0, 1.0);
    return Row(
      children: [
        SizedBox(
          width: 88,
          child: Text(
            date == null ? day.day : formatJalaliDay(date),
            style: theme.textTheme.bodySmall,
          ),
        ),
        Expanded(
          child: ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: Container(
              height: 8,
              color: colors.line.withValues(alpha: 0.35),
              alignment: AlignmentDirectional.centerStart,
              child: FractionallySizedBox(
                widthFactor: fraction,
                child: Container(color: colors.primary),
              ),
            ),
          ),
        ),
        const SizedBox(width: 10),
        SizedBox(
          width: 64,
          child: Text(
            day.tokens == 0 ? '—' : '${formatHours(day.hours)} ساعت',
            textAlign: TextAlign.end,
            style: theme.textTheme.bodySmall?.copyWith(
              color: day.tokens == 0 ? colors.neutral : colors.ink,
            ),
          ),
        ),
      ],
    );
  }
}

class _ErrorCard extends StatelessWidget {
  const _ErrorCard({required this.onRetry});

  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return SsCard(
      child: Column(
        children: [
          const Icon(Icons.cloud_off_outlined),
          const SizedBox(height: 8),
          const Text('تاریخچهٔ مصرف دریافت نشد.'),
          const SizedBox(height: 8),
          OutlinedButton(onPressed: onRetry, child: const Text('تلاش دوباره')),
        ],
      ),
    );
  }
}
