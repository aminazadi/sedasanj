import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/widgets/ss_widgets.dart';
import '../../../app/theme.dart';
import '../application/help_providers.dart';
import '../data/help_models.dart';

/// Search and browse the published help articles, FAQs and error codes.
class HelpCenterScreen extends ConsumerStatefulWidget {
  const HelpCenterScreen({super.key});

  @override
  ConsumerState<HelpCenterScreen> createState() => _HelpCenterScreenState();
}

class _HelpCenterScreenState extends ConsumerState<HelpCenterScreen> {
  final _search = TextEditingController();
  final _errorCode = TextEditingController();
  Timer? _debounce;
  String _query = '';
  String? _kind;

  @override
  void dispose() {
    _debounce?.cancel();
    _search.dispose();
    _errorCode.dispose();
    super.dispose();
  }

  void _onSearchChanged(String value) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 400), () {
      if (!mounted) return;
      setState(() => _query = value.trim());
    });
  }

  void _openErrorCode() {
    final code = _errorCode.text.trim().toUpperCase();
    if (code.isEmpty) return;
    context.push('/help/errors/${Uri.encodeComponent(code)}');
  }

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final results = ref.watch(helpSearchProvider((_query, _kind, 0)));

    return Scaffold(
      appBar: SsAppBar(title: const Text('مرکز راهنما')),
      body: ListView(
        padding: EdgeInsets.fromLTRB(
          16,
          16,
          16,
          24 + MediaQuery.paddingOf(context).bottom,
        ),
        children: [
          TextField(
            controller: _search,
            textInputAction: TextInputAction.search,
            onChanged: _onSearchChanged,
            decoration: InputDecoration(
              hintText: 'جست‌وجو در راهنما…',
              prefixIcon: const Icon(Icons.search),
              suffixIcon: _search.text.isEmpty
                  ? null
                  : IconButton(
                      tooltip: 'پاک کردن جست‌وجو',
                      icon: const Icon(Icons.close),
                      onPressed: () {
                        _search.clear();
                        _onSearchChanged('');
                      },
                    ),
              filled: true,
              fillColor: colors.canvas,
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(10),
                borderSide: BorderSide(color: colors.line),
              ),
              enabledBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(10),
                borderSide: BorderSide(color: colors.line),
              ),
            ),
          ),
          const SizedBox(height: 12),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: [
                _KindChip(
                  label: 'همه',
                  selected: _kind == null,
                  onSelected: () => setState(() => _kind = null),
                ),
                _KindChip(
                  label: 'مقاله',
                  selected: _kind == 'article',
                  onSelected: () => setState(() => _kind = 'article'),
                ),
                _KindChip(
                  label: 'سؤال متداول',
                  selected: _kind == 'faq',
                  onSelected: () => setState(() => _kind = 'faq'),
                ),
                _KindChip(
                  label: 'کد خطا',
                  selected: _kind == 'error',
                  onSelected: () => setState(() => _kind = 'error'),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          SsCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Icon(Icons.error_outline, color: colors.warning),
                    const SizedBox(width: 8),
                    Text(
                      'کد خطا دارید؟',
                      style: Theme.of(context).textTheme.titleSmall,
                    ),
                  ],
                ),
                const SizedBox(height: 4),
                Text(
                  'کد نمایش‌داده‌شده در پیام خطا را وارد کنید تا توضیح و راه‌حلش '
                  'را ببینید.',
                  style: Theme.of(context).textTheme.bodySmall,
                ),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _errorCode,
                        textCapitalization: TextCapitalization.characters,
                        textDirection: TextDirection.ltr,
                        textInputAction: TextInputAction.go,
                        onSubmitted: (_) => _openErrorCode(),
                        decoration: InputDecoration(
                          hintText: 'JN-AUTH-0001',
                          hintTextDirection: TextDirection.ltr,
                          isDense: true,
                          border: const OutlineInputBorder(),
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    FilledButton(
                      onPressed: _openErrorCode,
                      child: const Text('بررسی'),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),
          results.when(
            loading: () => const Padding(
              padding: EdgeInsets.symmetric(vertical: 40),
              child: Center(child: CircularProgressIndicator()),
            ),
            error: (error, _) => SsCard(
              child: Column(
                children: [
                  Text(
                    'دریافت راهنما ناموفق بود.',
                    style: Theme.of(context).textTheme.titleSmall,
                  ),
                  const SizedBox(height: 6),
                  Text(
                    '$error',
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                  const SizedBox(height: 12),
                  OutlinedButton.icon(
                    onPressed: () =>
                        ref.invalidate(helpSearchProvider((_query, _kind, 0))),
                    icon: const Icon(Icons.refresh),
                    label: const Text('تلاش دوباره'),
                  ),
                ],
              ),
            ),
            data: (page) {
              if (page.items.isEmpty) {
                return const SsEmptyState(
                  title: 'موردی پیدا نشد',
                  hint: 'عبارت دیگری جست‌وجو کنید یا فیلتر را بردارید.',
                );
              }
              return Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  SsSectionTitle(
                    title: _query.isEmpty
                        ? 'مقالات راهنما'
                        : 'نتیجه‌های «$_query»',
                    trailing: Text('${page.total}'),
                  ),
                  const SizedBox(height: 8),
                  for (final item in page.items) ...[
                    _ArticleTile(item: item),
                    const SizedBox(height: 8),
                  ],
                  if (page.total > page.items.length)
                    Text(
                      'برای دیدن بقیه، عبارت جست‌وجو را دقیق‌تر کنید.',
                      textAlign: TextAlign.center,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                ],
              );
            },
          ),
        ],
      ),
    );
  }
}

class _KindChip extends StatelessWidget {
  const _KindChip({
    required this.label,
    required this.selected,
    required this.onSelected,
  });

  final String label;
  final bool selected;
  final VoidCallback onSelected;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsetsDirectional.only(end: 8),
      child: ChoiceChip(
        label: Text(label),
        selected: selected,
        onSelected: (_) => onSelected(),
      ),
    );
  }
}

class _ArticleTile extends StatelessWidget {
  const _ArticleTile({required this.item});

  final HelpArticleSummary item;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    return SsCard(
      padding: EdgeInsets.zero,
      child: ListTile(
        leading: Icon(
          item.kind == 'error'
              ? Icons.report_gmailerrorred_outlined
              : item.kind == 'faq'
              ? Icons.quiz_outlined
              : Icons.article_outlined,
          color: colors.primary,
        ),
        title: Text(item.title),
        subtitle: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (item.summary.isNotEmpty) Text(item.summary),
            const SizedBox(height: 2),
            Text(
              [
                item.kindLabel,
                if (item.categoryTitle != null) item.categoryTitle!,
              ].join(' · '),
              style: Theme.of(
                context,
              ).textTheme.bodySmall?.copyWith(color: colors.neutral),
            ),
          ],
        ),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => context.push('/help/articles/${item.slug}'),
      ),
    );
  }
}
