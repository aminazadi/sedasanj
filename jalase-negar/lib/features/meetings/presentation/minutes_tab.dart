import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/widgets/markdown_view.dart';
import '../../../app/widgets/ss_toast.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/api_client.dart';
import '../../../core/utils/format.dart';
import '../data/meeting.dart';
import '../../settings/application/connection_controller.dart';

/// The minutes the server built, shown as a rendered document.
///
/// The server's `render_markdown` starts the text with the document's own `#`
/// title; that title becomes the header band instead of the first line of the
/// body, so the copy and refresh actions live in the band rather than in a
/// row that pushed the text down on its own.
class MinutesTab extends ConsumerStatefulWidget {
  const MinutesTab({
    super.key,
    required this.remoteMeetingId,
    this.workspace = kWorkspacePrimary,
  });

  final String remoteMeetingId;
  final String workspace;

  @override
  ConsumerState<MinutesTab> createState() => _MinutesTabState();
}

class _MinutesTabState extends ConsumerState<MinutesTab> {
  bool get _org => widget.workspace == kWorkspaceOrg;

  FutureProvider<MinutesResult> get _provider => _org
      ? orgMeetingMinutesProvider(widget.remoteMeetingId)
      : meetingMinutesProvider(widget.remoteMeetingId);

  /// The server moves the meeting along on its own, so polling is what makes
  /// the tab notice it finished without the user pulling anything to refresh.
  ///
  /// Owned here, next to the provider it reloads: a timer inside the
  /// "still building" widget would reload the provider, rebuild that widget and
  /// start another timer, so two would run and the tests would never settle.
  Timer? _poll;

  void _schedulePoll(MinutesResult result) {
    if (!result.processing) {
      _poll?.cancel();
      _poll = null;
      return;
    }
    _poll ??= Timer(const Duration(seconds: 5), () {
      _poll = null;
      if (mounted) ref.invalidate(_provider);
    });
  }

  @override
  void dispose() {
    _poll?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final minutes = ref.watch(_provider);
    minutes.whenData(_schedulePoll);
    return minutes.when(
      skipLoadingOnReload: true,
      loading: () => const Center(child: SsProcessingMark(size: 30)),
      error: (error, _) => MinutesMessage(
        message: error is ApiException
            ? error.message
            : 'دریافت صورت‌جلسه ناموفق بود؛ اینترنت را بررسی کنید و دوباره تلاش کنید.',
        onRefresh: () => ref.invalidate(_provider),
      ),
      data: (result) {
        final markdown = result.markdown;
        if (markdown == null || markdown.trim().isEmpty) {
          // "Nothing yet" is three different states; showing the same line for
          // all of them is what made a running meeting look stuck.
          return _MinutesWaiting(
            result: result,
            onRefresh: () => ref.invalidate(_provider),
          );
        }
        // The band title is the document's own `#` line when it has one. The
        // server always writes that line, but a stored copy from before it did
        // has none; then the text is shown whole with no band, rather than
        // under a generic title that says less than the text underneath it.
        final (title, body) = splitMinutesTitle(markdown);
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (title != null)
              SsSectionTitle(
                title: title,
                trailing: _MinutesActions(
                  markdown: markdown,
                  onRefresh: () => ref.invalidate(_provider),
                ),
              )
            else
              Align(
                alignment: AlignmentDirectional.centerEnd,
                child: Padding(
                  padding: const EdgeInsetsDirectional.only(top: 4, end: 8),
                  child: _MinutesActions(
                    markdown: markdown,
                    onRefresh: () => ref.invalidate(_provider),
                  ),
                ),
              ),
            Expanded(
              child: ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  MarkdownView(markdown: title == null ? markdown : body),
                ],
              ),
            ),
          ],
        );
      },
    );
  }
}

/// Splits the document's leading `# title` off the text.
///
/// Returns `(title, body)` when the text opens with a `#` line, and
/// `(null, markdown)` when it does not — the caller then shows the text whole
/// and invents no title. The server's `render_markdown` always writes the `#`
/// line, so the null case is a stored copy from before it did.
(String?, String) splitMinutesTitle(String markdown) {
  final text = markdown.replaceAll('\r\n', '\n');
  final lines = text.split('\n');
  final firstContent = lines.indexWhere((line) => line.trim().isNotEmpty);
  if (firstContent < 0) return (null, text);
  final heading = RegExp(
    r'^#\s+(\S.*)$',
  ).firstMatch(lines[firstContent].trim());
  if (heading == null) return (null, text);
  return (
    heading.group(1)!.trim(),
    lines.skip(firstContent + 1).join('\n').trimLeft(),
  );
}

/// Copy and refresh, drawn in the band's trailing slot (or at the end of the
/// first row when there is no band).
class _MinutesActions extends StatelessWidget {
  const _MinutesActions({required this.markdown, required this.onRefresh});

  final String markdown;
  final VoidCallback onRefresh;

  @override
  Widget build(BuildContext context) => Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      IconButton(
        icon: const Icon(Icons.copy_outlined),
        tooltip: 'کپی صورت‌جلسه',
        onPressed: () async {
          await Clipboard.setData(ClipboardData(text: markdown));
          if (context.mounted) {
            SsToastHost.show(context, 'صورت‌جلسه کپی شد.');
          }
        },
      ),
      IconButton(
        icon: const Icon(Icons.refresh),
        tooltip: 'به‌روزرسانی',
        onPressed: onRefresh,
      ),
    ],
  );
}

/// What the tab shows while there is no minutes text yet.
///
/// The three cases are deliberately distinct: a meeting the server is still
/// working on shows the stage and percent it reported, a stopped one says so
/// with its error code and offers a retry, and one the server has not started
/// yet asks for a little patience. Only the last case keeps the old wording.
///
/// Polling the meeting while it is being built belongs to [MinutesTab], which
/// already watches the provider: a timer here would reload the provider, rebuild
/// this widget and start another timer, and the tests would never settle.
class _MinutesWaiting extends StatelessWidget {
  const _MinutesWaiting({required this.result, required this.onRefresh});

  final MinutesResult result;
  final VoidCallback onRefresh;

  @override
  Widget build(BuildContext context) {
    if (result.processing) {
      final detail =
          result.progressDetail ??
          (result.status == 'receiving'
              ? 'در حال دریافت صدای جلسه'
              : 'در حال پردازش جلسه');
      return MinutesProgress(
        detail: detail,
        progressPct: result.progressPct,
        note:
            'صورت‌جلسه پس از پایان پردازش خودکار نمایش داده می‌شود؛ '
            'این صفحه هر نیم دقیقه خودکار به‌روز می‌شود.',
      );
    }
    if (result.stopped) {
      return MinutesMessage(
        message: result.errorCode == null
            ? 'پردازش این جلسه متوقف شده است؛ در پنل صداسنج «تلاش مجدد» را بزنید.'
            : 'پردازش این جلسه متوقف شد (${result.errorCode})؛ '
                  'در پنل صداسنج «تلاش مجدد» را بزنید.',
        onRefresh: onRefresh,
      );
    }
    return MinutesMessage(
      message:
          'صورت‌جلسه هنوز آماده نیست؛ پردازش جلسه شروع نشده است. '
          'پس از ارسال کامل جلسه کمی صبر کنید و دوباره بررسی کنید.',
      onRefresh: onRefresh,
    );
  }
}

/// A stage and a percent, for anything the server is still building.
class MinutesProgress extends StatelessWidget {
  const MinutesProgress({
    super.key,
    required this.detail,
    required this.progressPct,
    required this.note,
  });

  final String detail;
  final int progressPct;

  /// What happens next, in the caller's own words.
  final String note;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Center(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(24, 48, 24, 24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const SsProcessingMark(size: 44),
            const SizedBox(height: 16),
            Text(
              detail,
              textAlign: TextAlign.center,
              style: theme.textTheme.titleSmall,
            ),
            const SizedBox(height: 10),
            LinearProgressIndicator(value: progressPct.clamp(0, 100) / 100),
            const SizedBox(height: 8),
            Text(
              '${toPersianDigits('$progressPct')}٪ انجام شده؛ $note',
              textAlign: TextAlign.center,
              style: theme.textTheme.bodySmall,
            ),
          ],
        ),
      ),
    );
  }
}

/// A one-line state with a way out of it.
class MinutesMessage extends StatelessWidget {
  const MinutesMessage({
    super.key,
    required this.message,
    required this.onRefresh,
  });

  final String message;
  final VoidCallback onRefresh;

  @override
  Widget build(BuildContext context) => Center(
    child: Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(message, textAlign: TextAlign.center),
          const SizedBox(height: 12),
          OutlinedButton(
            onPressed: onRefresh,
            child: const Text('بررسی دوباره'),
          ),
        ],
      ),
    ),
  );
}
