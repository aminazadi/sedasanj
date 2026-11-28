import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/utils/format.dart';
import '../application/help_providers.dart';
import '../data/help_models.dart';

/// What an error code means and which article explains how to fix it.
class HelpErrorScreen extends ConsumerWidget {
  const HelpErrorScreen({super.key, required this.code});

  final String code;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final info = ref.watch(helpErrorProvider(code));
    return Scaffold(
      appBar: SsAppBar(title: const Text('کد خطا')),
      body: info.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => _NotFound(
          code: code,
          error: error,
          onRetry: () => ref.invalidate(helpErrorProvider(code)),
        ),
        data: (info) => _ErrorBody(info: info),
      ),
    );
  }
}

class _ErrorBody extends StatelessWidget {
  const _ErrorBody({required this.info});

  final HelpErrorInfo info;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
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
              Row(
                children: [
                  Icon(
                    _severityIcon(info.severity),
                    color: _severityColor(context, info.severity),
                  ),
                  const SizedBox(width: 8),
                  Text(
                    _severityLabel(info.severity),
                    style: theme.textTheme.titleSmall?.copyWith(
                      color: _severityColor(context, info.severity),
                    ),
                  ),
                  const Spacer(),
                  SelectableText(
                    toPersianDigits(info.code),
                    textDirection: TextDirection.ltr,
                    style: theme.textTheme.labelLarge,
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Text(info.title, style: theme.textTheme.titleLarge),
              if (info.quickAction.isNotEmpty) ...[
                const SizedBox(height: 10),
                Text(info.quickAction, style: theme.textTheme.bodyLarge),
              ],
            ],
          ),
        ),
        const SizedBox(height: 16),
        if (info.articlePublished && info.articleSlug != null)
          SsCard(
            padding: EdgeInsets.zero,
            child: ListTile(
              leading: const Icon(Icons.menu_book_outlined),
              title: Text(info.articleTitle ?? 'مقالهٔ راهنما'),
              subtitle: const Text('توضیح کامل و راه‌حل گام‌به‌گام'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => context.push('/help/articles/${info.articleSlug}'),
            ),
          )
        else
          SsCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'برای این کد مقاله‌ای ثبت نشده است.',
                  style: theme.textTheme.titleSmall,
                ),
                const SizedBox(height: 6),
                Text(
                  'این کد را برای پشتیبانی بفرستید تا دقیق بررسی شود.',
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: colors.neutral,
                  ),
                ),
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  onPressed: () => launchUrl(
                    Uri.parse('https://sedasanj.ir/contact'),
                    mode: LaunchMode.externalApplication,
                  ),
                  icon: const Icon(Icons.support_agent),
                  label: const Text('تماس با پشتیبانی'),
                ),
              ],
            ),
          ),
        const SizedBox(height: 16),
        Center(
          child: TextButton.icon(
            onPressed: () => context.push('/help'),
            icon: const Icon(Icons.search),
            label: const Text('جست‌وجو در مرکز راهنما'),
          ),
        ),
      ],
    );
  }

  static String _severityLabel(String severity) => switch (severity) {
    'warning' => 'هشدار',
    'info' => 'اطلاع',
    _ => 'خطا',
  };

  static IconData _severityIcon(String severity) => switch (severity) {
    'warning' => Icons.warning_amber_outlined,
    'info' => Icons.info_outline,
    _ => Icons.error_outline,
  };

  static Color _severityColor(BuildContext context, String severity) =>
      switch (severity) {
        'warning' => SsColors.of(context).warning,
        'info' => SsColors.of(context).primary,
        _ => SsColors.of(context).danger,
      };
}

class _NotFound extends StatelessWidget {
  const _NotFound({
    required this.code,
    required this.error,
    required this.onRetry,
  });

  final String code;
  final Object error;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.search_off, size: 48),
            const SizedBox(height: 12),
            Text(
              'کد «${toPersianDigits(code)}» پیدا نشد.',
              style: Theme.of(context).textTheme.titleMedium,
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 6),
            Text(
              '$error',
              style: Theme.of(context).textTheme.bodySmall,
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 16),
            OutlinedButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh),
              label: const Text('تلاش دوباره'),
            ),
          ],
        ),
      ),
    );
  }
}
