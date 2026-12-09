import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/api_client.dart';
import '../../../core/utils/format.dart';
import '../../catalog/application/catalog_providers.dart';
import '../application/library_providers.dart';
import 'documents_tab.dart';

/// Every document the account made, across meetings, with search by meeting
/// title. Opening one hands over to the same reader the meeting tab uses.
class DocumentLibraryScreen extends ConsumerStatefulWidget {
  const DocumentLibraryScreen({super.key, this.embedded = false});

  /// When true the page is a shell tab: the shell draws the header, so the
  /// screen returns only its body.
  final bool embedded;

  @override
  ConsumerState<DocumentLibraryScreen> createState() =>
      _DocumentLibraryScreenState();
}

class _DocumentLibraryScreenState extends ConsumerState<DocumentLibraryScreen> {
  final _search = TextEditingController();
  Timer? _debounce;
  var _query = '';

  @override
  void dispose() {
    _debounce?.cancel();
    _search.dispose();
    super.dispose();
  }

  void _onQuery(String value) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 400), () {
      if (mounted) setState(() => _query = value.trim());
    });
  }

  @override
  Widget build(BuildContext context) {
    final page = ref.watch(documentsLibraryProvider(_query));
    final titles = {
      for (final type
          in ref.watch(outputTypesProvider).value ?? const <OutputTypeInfo>[])
        type.code: type.title,
    };
    final body = SafeArea(
      top: false,
      child: RefreshIndicator(
        onRefresh: () async {
          ref.invalidate(documentsLibraryProvider(_query));
          await ref.read(documentsLibraryProvider(_query).future);
        },
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: EdgeInsets.fromLTRB(
            16,
            12,
            16,
            24 + MediaQuery.paddingOf(context).bottom,
          ),
          children: [
            TextField(
              controller: _search,
              onChanged: _onQuery,
              textInputAction: TextInputAction.search,
              decoration: InputDecoration(
                hintText: 'جست‌وجو در عنوان جلسه',
                prefixIcon: const Icon(Icons.search),
                suffixIcon: _search.text.isEmpty
                    ? null
                    : IconButton(
                        tooltip: 'پاک کردن',
                        icon: const Icon(Icons.close),
                        onPressed: () {
                          _search.clear();
                          _onQuery('');
                        },
                      ),
                border: const OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 12),
            page.when(
              skipLoadingOnReload: true,
              loading: () => const Padding(
                padding: EdgeInsets.symmetric(vertical: 48),
                child: Center(child: SsProcessingMark(size: 30)),
              ),
              error: (error, _) => _ErrorCard(
                onRetry: () => ref.invalidate(documentsLibraryProvider(_query)),
              ),
              data: (page) => page.items.isEmpty
                  ? SsEmptyState(
                      title: 'سندی پیدا نشد',
                      hint: _query.isEmpty
                          ? 'بعد از پردازش جلسه، سندهای ساخته‌شده اینجا جمع می‌شوند.'
                          : 'عنوان دیگری را جست‌وجو کنید.',
                    )
                  : Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text(
                          '${formatCount(page.total)} سند',
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                        const SizedBox(height: 8),
                        for (final item in page.items) ...[
                          _DocumentTile(
                            item: item,
                            typeTitle: titles[item.outputType] ?? 'سند',
                            onTap: () =>
                                // The shell route keeps its own nested
                                // navigator, so the default push would open
                                // the reader inside the shell body and leave
                                // the shell header and bottom bar on screen
                                // around it. The reader is a full page with
                                // its own header: push it over the shell.
                                Navigator.of(
                                  context,
                                  rootNavigator: true,
                                ).push<void>(
                                  MaterialPageRoute(
                                    builder: (_) => DocumentScreen(
                                      documentId: item.id,
                                      title:
                                          titles[item.outputType] ??
                                          item.outputType,
                                    ),
                                  ),
                                ),
                          ),
                          const SizedBox(height: 8),
                        ],
                      ],
                    ),
            ),
          ],
        ),
      ),
    );
    if (widget.embedded) return body;
    return Scaffold(
      appBar: SsAppBar(title: const Text('کتابخانهٔ اسناد')),
      body: body,
    );
  }
}

class _DocumentTile extends StatelessWidget {
  const _DocumentTile({
    required this.item,
    required this.typeTitle,
    required this.onTap,
  });

  final LibraryDocument item;
  final String typeTitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    final (label, tone) = switch (item.status) {
      'done' => ('آماده', colors.success),
      'failed' => ('ناموفق', colors.danger),
      _ => ('در حال ساخت', colors.warning),
    };
    final when = item.updatedAt;
    return SsCard(
      onTap: onTap,
      child: Row(
        children: [
          Container(
            width: 38,
            height: 38,
            decoration: BoxDecoration(
              color: colors.selected,
              borderRadius: BorderRadius.circular(8),
            ),
            child: Icon(Icons.description_outlined, color: colors.primary),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  item.meetingTitle.isEmpty ? typeTitle : item.meetingTitle,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: theme.textTheme.titleSmall,
                ),
                const SizedBox(height: 2),
                Text(
                  [
                    typeTitle,
                    if (when != null) formatJalaliDay(when),
                  ].join(' · '),
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: colors.neutral,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 8),
          SsBadge(label, color: tone),
        ],
      ),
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
          const Text('کتابخانه دریافت نشد.'),
          const SizedBox(height: 8),
          OutlinedButton(onPressed: onRetry, child: const Text('تلاش دوباره')),
        ],
      ),
    );
  }
}
