import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/markdown_view.dart';
import '../../../app/widgets/ss_toast.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/api_client.dart';
import '../../catalog/application/catalog_providers.dart';
import '../../documents/presentation/documents_tab.dart';
import '../../settings/application/connection_controller.dart';
import '../data/meeting.dart';
import 'minutes_tab.dart';

/// The document of the category chosen before recording («تقریر دروس حوزوی»
/// and the like), shown in the output tab under the category's own name.
///
/// The category picked at recording time decides what the meeting's output is,
/// so its tab comes first and carries the document itself; the built-in minutes
/// keeps [MinutesTab] and its «صورت‌جلسه» name. When the document is not on the
/// server yet the tab says which state it is in — the meeting is still being
/// processed, the document is queued/running with its own percent, it failed, or
/// the text never reached the server — instead of looking like an empty tab.
class CategoryDocumentTab extends ConsumerStatefulWidget {
  const CategoryDocumentTab({
    super.key,
    required this.remoteMeetingId,
    required this.outputTypeCode,
    this.workspace = kWorkspacePrimary,
  });

  final String remoteMeetingId;

  /// The category chosen before recording; never the built-in minutes here.
  final String outputTypeCode;
  final String workspace;

  @override
  ConsumerState<CategoryDocumentTab> createState() =>
      _CategoryDocumentTabState();
}

class _CategoryDocumentTabState extends ConsumerState<CategoryDocumentTab> {
  bool get _org => widget.workspace == kWorkspaceOrg;

  FutureProvider<List<DocumentInfo>> get _documents => _org
      ? orgMeetingDocumentsProvider(widget.remoteMeetingId)
      : meetingDocumentsProvider(widget.remoteMeetingId);

  FutureProvider<MinutesResult> get _minutes => _org
      ? orgMeetingMinutesProvider(widget.remoteMeetingId)
      : meetingMinutesProvider(widget.remoteMeetingId);

  DocumentInfo? get _document {
    final docs = ref.watch(_documents).value ?? const <DocumentInfo>[];
    for (final doc in docs) {
      if (doc.outputType == widget.outputTypeCode) return doc;
    }
    return null;
  }

  void _refresh() {
    ref
      ..invalidate(_documents)
      ..invalidate(_minutes);
  }

  /// The document, its detail, and the meeting itself are all moving on their
  /// own while something is being built, so the tab checks back rather than
  /// leaving the user with a stale line. Owned here, like [MinutesTab]'s timer,
  /// so a rebuild can never start a second one.
  bool get _polling {
    final doc = _document;
    if (doc != null) return doc.inProgress;
    return ref.watch(_minutes).value?.processing ?? false;
  }

  Timer? _poll;

  void _schedulePoll() {
    if (!_polling) {
      _poll?.cancel();
      _poll = null;
      return;
    }
    _poll ??= Timer(const Duration(seconds: 5), () {
      _poll = null;
      if (mounted) _refresh();
    });
  }

  @override
  void dispose() {
    _poll?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final docs = ref.watch(_documents);
    final minutes = ref.watch(_minutes);
    WidgetsBinding.instance.addPostFrameCallback(
      (_) => mounted ? _schedulePoll() : null,
    );
    if ((docs.isLoading && !docs.hasValue) ||
        (minutes.isLoading && !minutes.hasValue)) {
      return const Center(child: SsProcessingMark(size: 30));
    }
    final document = _document;
    if (document != null) {
      return _DocumentPanel(
        document: document,
        workspace: widget.workspace,
        onRefresh: _refresh,
        onChanged: _refresh,
      );
    }
    final result = minutes.value;
    if (result != null && result.processing) {
      return MinutesProgress(
        detail: result.progressDetail ?? 'در حال آماده‌سازی متن جلسه',
        progressPct: result.progressPct,
        note:
            'سند «$_title» پس از پایان پردازش خودکار نمایش داده می‌شود؛ '
            'این صفحه هر چند ثانیه خودکار به‌روز می‌شود.',
      );
    }
    if (result != null && result.stopped) {
      return MinutesMessage(
        message: result.errorCode == null
            ? 'پردازش این جلسه متوقف شده است؛ در پنل صداسنج «تلاش مجدد» را بزنید.'
            : 'پردازش این جلسه متوقف شد (${result.errorCode})؛ '
                  'در پنل صداسنج «تلاش مجدد» را بزنید.',
        onRefresh: _refresh,
      );
    }
    if (minutes.hasError || docs.hasError) {
      final error = minutes.error ?? docs.error;
      return MinutesMessage(
        message: error is ApiException
            ? error.message
            : 'دریافت سند این جلسه ناموفق بود؛ اینترنت را بررسی کنید و دوباره تلاش کنید.',
        onRefresh: _refresh,
      );
    }
    return _NoDocumentYet(
      title: _title,
      busy: _busy,
      onCreate: _create,
      onRefresh: _refresh,
    );
  }

  String get _title =>
      _category?.title ?? _document?.outputType ?? widget.outputTypeCode;

  OutputTypeInfo? get _category {
    final types = ref.watch(outputTypesProvider).value;
    if (types == null) return null;
    for (final type in types) {
      if (type.code == widget.outputTypeCode) return type;
    }
    return null;
  }

  bool _busy = false;

  /// Starts the chosen category's document when the server never did — the
  /// meeting was queued before the chosen category was understood, or its job
  /// was lost. The route is idempotent per category, so this cannot duplicate
  /// a document that already exists.
  Future<void> _create() async {
    setState(() => _busy = true);
    try {
      await (await ref.read(
        workspaceClientProvider(widget.workspace).future,
      )).createDocuments(widget.remoteMeetingId, [
        (code: widget.outputTypeCode, values: const <String, String>{}),
      ]);
      if (mounted) SsToastHost.show(context, 'ساخت سند شروع شد.');
      _refresh();
    } on Object catch (e) {
      if (mounted) SsToastHost.show(context, _documentErrorText(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }
}

/// One document of the chosen category: its title band with copy and refresh,
/// then the rendered text, and the ways to remake or export it.
class _DocumentPanel extends ConsumerStatefulWidget {
  const _DocumentPanel({
    required this.document,
    required this.workspace,
    required this.onRefresh,
    required this.onChanged,
  });

  final DocumentInfo document;
  final String workspace;
  final VoidCallback onRefresh;
  final VoidCallback onChanged;

  @override
  ConsumerState<_DocumentPanel> createState() => _DocumentPanelState();
}

class _DocumentPanelState extends ConsumerState<_DocumentPanel> {
  bool _busy = false;

  FutureProvider<DocumentDetail> get _detail =>
      widget.workspace == kWorkspaceOrg
      ? orgDocumentDetailProvider(widget.document.id)
      : documentDetailProvider(widget.document.id);

  @override
  void didUpdateWidget(covariant _DocumentPanel oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.document.id != widget.document.id ||
        oldWidget.workspace != widget.workspace ||
        oldWidget.document.status != widget.document.status ||
        oldWidget.document.selectedVersion != widget.document.selectedVersion) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) ref.invalidate(_detail);
      });
    }
  }

  void _refresh() {
    ref.invalidate(_detail);
    widget.onRefresh();
  }

  Future<void> _regenerate() async {
    setState(() => _busy = true);
    try {
      await (await ref.read(
        workspaceClientProvider(widget.workspace).future,
      )).regenerateDocument(widget.document.id);
      if (!mounted) return;
      SsToastHost.show(context, 'ساخت دوباره شروع شد.');
      widget.onChanged();
    } on Object catch (e) {
      if (mounted) SsToastHost.show(context, _documentErrorText(e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final title = _titleOf(context);
    final detail = ref.watch(_detail);
    final info = widget.document;
    if (info.inProgress) {
      return MinutesProgress(
        detail: 'در حال ساخت سند «$title»',
        progressPct: info.progressPct,
        note: 'سند پس از پایان ساخت خودکار نمایش داده می‌شود؛ منتظر بمانید.',
      );
    }
    if (info.status != 'failed' && detail.isLoading && !detail.hasValue) {
      return const Center(child: SsProcessingMark(size: 30));
    }
    if (info.status != 'failed' &&
        detail.hasValue &&
        (detail.value!.info.status != info.status ||
            detail.value!.info.selectedVersion != info.selectedVersion)) {
      return MinutesMessage(
        message:
            'وضعیت سند تغییر کرده است؛ برای دریافت نسخهٔ جدید دوباره بررسی کنید.',
        onRefresh: _refresh,
      );
    }
    if (info.status == 'failed' || detail.value?.markdown == null) {
      return MinutesMessage(
        message: info.status == 'failed'
            ? 'ساخت سند «$title» ناموفق بود (${info.errorCode ?? 'document_generation_failed'})؛ '
                  '«ساخت دوباره» را بزنید. اگر ادامه داشت، چند دقیقهٔ دیگر امتحان کنید.'
            : 'متن سند «$title» هنوز از سرور نرسیده است؛ دوباره بررسی کنید.',
        onRefresh: _refresh,
      );
    }
    final markdown = detail.value!.markdown!;
    final (docTitle, body) = splitMinutesTitle(markdown);
    final band = docTitle ?? title;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SsSectionTitle(
          title: band,
          trailing: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              IconButton(
                icon: const Icon(Icons.copy_outlined),
                tooltip: 'کپی سند',
                onPressed: () async {
                  await Clipboard.setData(ClipboardData(text: markdown));
                  if (context.mounted) {
                    SsToastHost.show(context, 'سند کپی شد.');
                  }
                },
              ),
              IconButton(
                icon: const Icon(Icons.open_in_new),
                tooltip: 'صفحهٔ کامل سند',
                onPressed: () => Navigator.of(context).push<void>(
                  MaterialPageRoute(
                    builder: (_) => DocumentScreen(
                      documentId: widget.document.id,
                      title: band,
                      workspace: widget.workspace,
                    ),
                  ),
                ),
              ),
              IconButton(
                icon: const Icon(Icons.refresh),
                tooltip: 'به‌روزرسانی',
                onPressed: _refresh,
              ),
            ],
          ),
        ),
        Expanded(
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              MarkdownView(markdown: docTitle == null ? markdown : body),
              const SizedBox(height: 16),
              OutlinedButton.icon(
                icon: const Icon(Icons.refresh),
                label: const Text('ساخت دوباره (نسخهٔ جدید)'),
                onPressed: _busy ? null : _regenerate,
              ),
            ],
          ),
        ),
      ],
    );
  }

  /// The band says the category's name, so the tab and the band agree even when
  /// the document carries a title of its own from the model.
  String _titleOf(BuildContext context) {
    final types = ref.watch(outputTypesProvider).value;
    for (final type in types ?? const <OutputTypeInfo>[]) {
      if (type.code == widget.document.outputType) return type.title;
    }
    return widget.document.outputType;
  }
}

String _documentErrorText(Object error) => error is ApiException
    ? error.message
    : 'ارتباط با سرور برقرار نشد؛ اینترنت را بررسی کنید و دوباره تلاش کنید.';

/// The meeting's category is set, but the server has no document for it yet:
/// the text has not arrived (the meeting is not finished), or it arrived and the
/// document is still being created.
class _NoDocumentYet extends StatelessWidget {
  const _NoDocumentYet({
    required this.title,
    required this.busy,
    required this.onCreate,
    required this.onRefresh,
  });

  final String title;
  final bool busy;
  final VoidCallback onCreate;
  final VoidCallback onRefresh;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.description_outlined, size: 48, color: colors.primary),
            const SizedBox(height: 12),
            Text(
              'سند «$title» هنوز ساخته نشده است.',
              textAlign: TextAlign.center,
              style: theme.textTheme.titleSmall,
            ),
            const SizedBox(height: 8),
            Text(
              'متنی که در تب «متن جلسه» می‌بینید باید در سرور ثبت شود تا '
              'سند ساخته شود؛ اگر متن ارسال نشده است، «ارسال متن این جلسه» را بزنید.',
              textAlign: TextAlign.center,
              style: theme.textTheme.bodySmall,
            ),
            const SizedBox(height: 16),
            Wrap(
              alignment: WrapAlignment.center,
              spacing: 8,
              runSpacing: 8,
              children: [
                FilledButton.icon(
                  icon: const Icon(Icons.auto_awesome_outlined, size: 18),
                  label: Text(busy ? 'در حال ارسال…' : 'ساخت این سند'),
                  onPressed: busy ? null : onCreate,
                ),
                OutlinedButton(
                  onPressed: onRefresh,
                  child: const Text('بررسی دوباره'),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
