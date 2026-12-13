import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_toast.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/providers.dart';
import '../../../core/utils/format.dart';
import '../../../core/platform/api_client.dart';
import '../../settings/application/connection_controller.dart';
import '../../settings/application/speaker_diarization_controller.dart';
import 'minutes_tab.dart';
import '../application/meeting_providers.dart';
import '../application/meeting_sync.dart';
import '../application/recover_transcript.dart';
import '../data/attendee.dart';
import '../data/meeting.dart';
import '../data/transcript_edit.dart';
import 'audio_waveform_player.dart';
import 'meeting_output_tab.dart';
import 'share_meeting_audio.dart';
import 'send_meeting_action.dart';
import 'speaker_lines_card.dart';
import 'transcript_editor.dart';

/// Plays the recording and shows the transcript stored for the meeting.
class MeetingDetailScreen extends ConsumerStatefulWidget {
  const MeetingDetailScreen({super.key, required this.meetingId});

  final String meetingId;

  @override
  ConsumerState<MeetingDetailScreen> createState() =>
      _MeetingDetailScreenState();
}

class _MeetingDetailScreenState extends ConsumerState<MeetingDetailScreen> {
  final _editorKey = GlobalKey<TranscriptEditorState>();
  final _playerKey = GlobalKey();
  final _transcriptStatus = ValueNotifier<Widget?>(null);

  static const _noticeDismissedKey = 'transcript_edit_notice_dismissed';
  bool _noticeDismissed = false;

  @override
  void initState() {
    super.initState();
    _loadNoticeDismissed();
  }

  Future<void> _loadNoticeDismissed() async {
    try {
      final db = await ref.read(appDatabaseProvider.future);
      final dismissed = await db.getSetting(_noticeDismissedKey) == '1';
      if (mounted && dismissed) setState(() => _noticeDismissed = true);
    } catch (_) {
      // A courtesy hint: if settings cannot be read, keep showing it.
    }
  }

  Future<void> _dismissNotice() async {
    setState(() => _noticeDismissed = true);
    try {
      final db = await ref.read(appDatabaseProvider.future);
      await db.setSetting(_noticeDismissedKey, '1');
    } catch (_) {
      // It stays hidden on this screen even if the choice cannot be stored.
    }
  }

  @override
  void dispose() {
    _transcriptStatus.dispose();
    super.dispose();
  }

  String get meetingId => widget.meetingId;

  /// The tab order is decided once per opened meeting: a meeting that finishes
  /// processing while it is open must not move the tab under the user.
  String? _tabOrderMeetingId;
  bool _outputFirst = false;

  bool _outputFirstFor(Meeting meeting) {
    if (_tabOrderMeetingId != meeting.id) {
      _tabOrderMeetingId = meeting.id;
      _outputFirst = meeting.status == MeetingStatus.complete;
    }
    return _outputFirst;
  }

  @override
  Widget build(BuildContext context) {
    if (meetingId.startsWith('cloud-')) {
      return _CloudMeetingDetail(id: meetingId);
    }
    final detail = ref.watch(meetingDetailProvider(meetingId));

    // A save reloads the meeting; keep the editor on screen meanwhile.
    return detail.when(
      skipLoadingOnReload: true,
      loading: () =>
          const Scaffold(body: Center(child: SsProcessingMark(size: 30))),
      error: (error, _) => Scaffold(body: Center(child: Text('خطا: $error'))),
      data: (data) {
        if (data == null) {
          return const Scaffold(body: Center(child: Text('جلسه پیدا نشد')));
        }

        final transcript = transcriptEditorText(data.segments);

        final hasSpeakers = data.segments.any((s) => s.speaker != null);
        final showSpeakers = transcript.isNotEmpty;
        final attendees =
            ref.watch(meetingAttendeesProvider(meetingId)).value ??
            const <Attendee>[];
        final showAttendees = attendees.isNotEmpty;
        // The output tab is always offered: categories show even before the meeting
        // reaches the server.
        final tabCount = 2 + (showSpeakers ? 1 : 0) + (showAttendees ? 1 : 0);
        final canSend = canSendMeetingText(
          data.meeting,
          hasText: transcript.isNotEmpty,
        );
        final editNotice = _editNotice(data.meeting);
        final noticeAction = data.meeting.textSyncPending
            ? 'ارسال دوباره به صداسنج'
            : null;

        final uri = GoRouterState.of(context).uri;
        // A processed meeting opens on its result: «خروجی» first and selected
        // by default. Until then «متن جلسه» stays first, but the output still
        // comes before speakers and attendees so those stay at the end.
        final outputFirst = _outputFirstFor(data.meeting);
        final tabIds = [
          if (outputFirst) 'output',
          'transcript',
          if (!outputFirst) 'output',
          if (showSpeakers) 'speakers',
          if (showAttendees) 'attendees',
        ];
        final outputTab = MeetingOutputTab(
          meetingId: meetingId,
          remoteMeetingId: data.meeting.remoteMeetingId,
          workspace: data.meeting.workspace,
          accountId: data.meeting.accountId,
          destination: data.meeting.destination,
          outputTypeCode: data.meeting.outputTypeCode,
        );
        final tabIndex = tabIds.indexOf(uri.queryParameters['tab'] ?? '');
        return DefaultTabController(
          initialIndex: tabIndex < 0 ? 0 : tabIndex,
          length: tabCount,
          child: Scaffold(
            appBar: SsAppBar(
              actions: [_MeetingMenu(meeting: data.meeting, canSend: canSend)],
              title: Hero(
                tag: 'meeting-title-${data.meeting.id}',
                child: Material(
                  type: MaterialType.transparency,
                  child: Text(
                    data.meeting.title,
                    style: Theme.of(context).appBarTheme.titleTextStyle,
                  ),
                ),
              ),
              bottom: tabCount > 1
                  ? TabBar(
                      onTap: (index) {
                        if (tabIds[index] == uri.queryParameters['tab']) return;
                        context.replace(
                          uri
                              .replace(
                                queryParameters: {
                                  ...uri.queryParameters,
                                  'tab': tabIds[index],
                                },
                              )
                              .toString(),
                        );
                      },
                      tabs: [
                        if (outputFirst)
                          const Tab(
                            icon: Icon(Icons.auto_awesome_outlined),
                            text: 'خروجی',
                          ),
                        const Tab(icon: Icon(Icons.notes), text: 'متن جلسه'),
                        if (!outputFirst)
                          const Tab(
                            icon: Icon(Icons.auto_awesome_outlined),
                            text: 'خروجی',
                          ),
                        if (showSpeakers)
                          const Tab(
                            icon: Icon(Icons.record_voice_over_outlined),
                            text: 'گوینده‌ها',
                          ),
                        if (showAttendees)
                          const Tab(
                            icon: Icon(Icons.groups_outlined),
                            text: 'حاضران',
                          ),
                      ],
                    )
                  : null,
            ),
            // Hidden (not disposed) while the keyboard is up so editing keeps
            // the whole screen and the playback position survives.
            bottomNavigationBar: Visibility(
              visible: MediaQuery.viewInsetsOf(context).bottom == 0,
              maintainState: true,
              child: Builder(
                builder: (context) => AnimatedBuilder(
                  animation: DefaultTabController.of(context),
                  builder: (context, _) => Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      if (tabIds[DefaultTabController.of(context).index] ==
                          'transcript') ...[
                        if (editNotice != null && !_noticeDismissed)
                          _FloatingNotice(
                            message: editNotice,
                            actionLabel: noticeAction,
                            onAction: () => _retrySync(context, ref),
                            onClose: _dismissNotice,
                          ),
                        ValueListenableBuilder<Widget?>(
                          valueListenable: _transcriptStatus,
                          builder: (context, status, _) =>
                              status ?? const SizedBox.shrink(),
                        ),
                      ],
                      AudioWaveformPlayer(
                        key: _playerKey,
                        path: data.meeting.audioPath,
                      ),
                    ],
                  ),
                ),
              ),
            ),
            body: Column(
              children: [
                _MeetingAnalysisStatus(meeting: data.meeting),
                if (data.meeting.error case final warning?
                    when warning.contains('JN-UPL-0002'))
                  Padding(
                    padding: const EdgeInsets.all(12),
                    child: Column(
                      children: [
                        Text(warning),
                        TextButton(
                          onPressed: data.meeting.audioRetry
                              ? null
                              : () async {
                                  final queued = await ref
                                      .read(meetingActionsProvider(meetingId))
                                      .retryAudio();
                                  if (context.mounted && !queued) {
                                    SsToastHost.show(
                                      context,
                                      'اتصال مقصد و فایل ضبط را بررسی کنید و دوباره تلاش کنید.',
                                    );
                                  }
                                },
                          child: Text(
                            data.meeting.audioRetry
                                ? 'در حال بازیابی صدا'
                                : 'ارسال دوبارهٔ صدا',
                          ),
                        ),
                      ],
                    ),
                  ),
                Expanded(
                  child: tabCount > 1
                      ? TabBarView(
                          physics: const NeverScrollableScrollPhysics(),
                          children: [
                            if (outputFirst) outputTab,
                            _transcriptTab(context, ref, data, transcript),
                            if (!outputFirst) outputTab,
                            if (showSpeakers)
                              _speakersTab(context, ref, data, hasSpeakers),
                            if (showAttendees)
                              _AttendeesTab(
                                attendees: attendees,
                                segments: data.segments,
                              ),
                          ],
                        )
                      : _transcriptTab(context, ref, data, transcript),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _speakersTab(
    BuildContext context,
    WidgetRef ref,
    MeetingDetail data,
    bool hasSpeakers,
  ) {
    final locked = data.meeting.status == MeetingStatus.uploading;
    final diarizationOn =
        ref.watch(speakerDiarizationEnabledProvider).asData?.value == true;
    if (data.meeting.analyzingSpeakers) {
      return Consumer(
        builder: (context, ref, _) => MinutesProgress(
          detail: 'تحلیل گویندگان',
          progressPct: ref.watch(speakerProgressProvider)[meetingId] ?? 0,
          note: 'گویندگان پس از پایان تحلیل مشخص می‌شوند.',
        ),
      );
    }
    if (!hasSpeakers && diarizationOn) {
      return SsEmptyState(
        title: 'گوینده‌ها هنوز استخراج نشده‌اند',
        hint: 'با تحلیل صدای جلسه، گوینده‌ی هر خط مشخص می‌شود.',
        action: FilledButton.icon(
          icon: const Icon(Icons.record_voice_over_outlined, size: 18),
          label: const Text('استخراج گوینده‌ها'),
          onPressed: locked
              ? null
              : () => runPreciseWithToast(context, ref, meetingId),
        ),
      );
    }
    return SpeakerLinesCard(
      meetingId: meetingId,
      segments: data.segments,
      editable: !locked,
      notice: data.meeting.speakersState == 'failed'
          ? const ListTile(
              leading: Icon(Icons.info_outline),
              title: Text(
                'تحلیل کامل نشد. برای تلاش مجدد «تحلیل دوباره» را بزنید.',
              ),
            )
          : data.meeting.speakersState == 'skipped'
          ? const ListTile(
              leading: Icon(Icons.info_outline),
              title: Text(
                'تحلیل گویندگان انجام نشد چون در تنظیمات خاموش بود. برای تحلیل، '
                'آن را روشن کنید و «تحلیل دوباره» را بزنید.',
              ),
            )
          : null,
    );
  }

  Widget _transcriptTab(
    BuildContext context,
    WidgetRef ref,
    MeetingDetail data,
    String transcript,
  ) {
    if (transcript.isEmpty) {
      return ListView(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
        children: [const _EmptyTranscriptCard()],
      );
    }
    // The editor fills the tab edge to edge: no card, margin or border.
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          child: TranscriptEditor(
            key: _editorKey,
            statusDestination: _transcriptStatus,
            savedText: transcript,
            readOnly: data.meeting.status == MeetingStatus.uploading,
            onSave: (text) => ref
                .read(meetingActionsProvider(meetingId))
                .saveTranscript(text),
          ),
        ),
      ],
    );
  }

  Future<void> _retrySync(BuildContext context, WidgetRef ref) async {
    final save = await ref
        .read(meetingActionsProvider(meetingId))
        .retryTextSync();
    if (!context.mounted) return;
    SsToastHost.show(
      context,
      save.result == TranscriptSaveResult.synced
          ? 'ویرایش برای صداسنج ارسال شد'
          : 'ارسال نشد؛ ${save.problem ?? 'دوباره امتحان کنید'}',
    );
  }

  /// What the user should know before editing text SedaSanj may hold.
  String? _editNotice(Meeting meeting) {
    if (meeting.status == MeetingStatus.uploading) {
      return 'متن در حال ارسال به صداسنج است؛ پس از پایان ارسال می‌توانید آن را ویرایش کنید.';
    }
    if (!isTextSentToServer(meeting)) return null;
    if (meeting.textSyncPending) {
      return 'ویرایش‌های ذخیره‌شدهٔ این جلسه هنوز به صداسنج نرسیده‌اند؛ متن و '
          'صورت‌جلسهٔ پنل تا ارسال، همان نسخهٔ قبلی است.';
    }
    return 'این متن پیش‌تر برای صداسنج ارسال شده است؛ با زدن «ذخیره ویرایش» یا '
        'خروج از صفحه، متن پنل به‌روز و صورت‌جلسه دوباره ساخته می‌شود.';
  }
}

class _CloudMeetingDetail extends ConsumerWidget {
  const _CloudMeetingDetail({required this.id});

  final String id;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final entry = ref.watch(cloudMeetingProvider(id));
    if (entry == null) {
      final loading = ref
          .watch(meetingSyncScopesProvider)
          .any((scope) => ref.watch(meetingSyncProvider(scope)).isLoading);
      return Scaffold(
        appBar: SsAppBar(title: const Text('جلسه')),
        body: Center(
          child: loading
              ? const SsProcessingMark(size: 30)
              : const Text(
                  'جلسه در اتصال فعلی در دسترس نیست. فهرست را تازه کنید.',
                ),
        ),
      );
    }
    final meeting = entry.toMeeting();
    final transcript = cloudTranscriptProvider((entry.scope, entry.remote.id));
    final uri = GoRouterState.of(context).uri;
    final output = uri.queryParameters['tab'] == 'output';
    return DefaultTabController(
      key: ValueKey(output),
      initialIndex: output ? 1 : 0,
      length: 2,
      child: Scaffold(
        appBar: SsAppBar(
          title: Text(meeting.title),
          bottom: TabBar(
            onTap: (index) {
              if ((index == 1) == output) return;
              context.replace(
                uri
                    .replace(
                      queryParameters: {
                        ...uri.queryParameters,
                        'tab': index == 1 ? 'output' : 'transcript',
                      },
                    )
                    .toString(),
              );
            },
            tabs: const [
              Tab(text: 'گفت‌وگو'),
              Tab(text: 'خروجی جلسه'),
            ],
          ),
        ),
        body: output
            ? MeetingOutputTab(
                remoteMeetingId: meeting.remoteMeetingId,
                workspace: meeting.workspace,
                accountId: meeting.accountId,
                destination: meeting.destination,
                outputTypeCode: meeting.outputTypeCode,
              )
            : ref
                  .watch(transcript)
                  .when(
                    loading: () =>
                        const Center(child: SsProcessingMark(size: 30)),
                    error: (_, _) => SsEmptyState(
                      title: 'دریافت گفت‌وگو کامل نشد',
                      hint:
                          'اتصال را بررسی کنید و دوباره تلاش کنید. ($meetingSyncErrorCode)',
                      action: TextButton(
                        onPressed: () => ref.invalidate(transcript),
                        child: const Text('تلاش مجدد'),
                      ),
                    ),
                    data: (text) => ListView(
                      padding: const EdgeInsets.all(16),
                      children: [
                        if (text.isEmpty)
                          const Text(
                            'متن این جلسه هنوز در صداسنج آماده نیست. پس از پردازش دوباره بررسی کنید.',
                          )
                        else
                          SelectableText(text),
                      ],
                    ),
                  ),
      ),
    );
  }
}

/// Dropdown at the end of the app bar, opposite the title: rename or delete.
class _MeetingMenu extends ConsumerWidget {
  const _MeetingMenu({required this.meeting, required this.canSend});

  final Meeting meeting;
  final bool canSend;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    PopupMenuItem<String> item(
      String value,
      IconData icon,
      String label, {
      Color? color,
      bool enabled = true,
    }) => PopupMenuItem<String>(
      value: value,
      enabled: enabled,
      child: Row(
        children: [
          Icon(icon, size: 18, color: color ?? SsColors.of(context).ink),
          const SizedBox(width: 10),
          Flexible(
            child: Text(label, style: TextStyle(color: color)),
          ),
        ],
      ),
    );

    return PopupMenuButton<String>(
      icon: const Icon(Icons.more_vert),
      tooltip: 'گزینه‌ها',
      shape: RoundedRectangleBorder(
        borderRadius: const BorderRadius.all(Radius.circular(8)),
        side: BorderSide(color: SsColors.of(context).line),
      ),
      position: PopupMenuPosition.under,
      onSelected: (value) => switch (value) {
        'rename' => _rename(context, ref),
        'send' =>
          canSend
              ? sendMeetingToSedasanj(context, ref, meeting.id)
              : SsToastHost.show(
                  context,
                  'ارسال در وضعیت فعلی جلسه ممکن نیست؛ ابتدا از آماده بودن متن و پایان پردازش مطمئن شوید.',
                ),
        'share' => shareMeetingAudio(context, meeting),
        'recover' => _recover(context, ref, meeting),
        _ => _confirmDelete(context, ref),
      },
      itemBuilder: (context) => [
        item('rename', Icons.edit_outlined, 'ویرایش عنوان'),
        item(
          'send',
          Icons.cloud_upload_outlined,
          'ارسال به صداسنج',
          enabled: canSend,
        ),
        if (canRecoverTranscript &&
            meeting.status == MeetingStatus.recorded &&
            meeting.recordingState == 'finished' &&
            meeting.textRevision == 0 &&
            meeting.audioPath.isNotEmpty)
          item(
            'recover',
            Icons.subtitles_outlined,
            'رونویسی آفلاین فایل',
            enabled: ref.read(recoveringMeetingProvider) == null,
          ),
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

  Future<void> _recover(BuildContext context, WidgetRef ref, Meeting meeting) async {
    SsToastHost.show(context, 'رونویسی آفلاین شروع شد.');
    final message = await ref.read(recoveringMeetingProvider.notifier).recover(meeting);
    if (context.mounted) SsToastHost.show(context, message);
  }

  Future<void> _rename(BuildContext context, WidgetRef ref) async {
    final title = await showDialog<String>(
      context: context,
      builder: (context) =>
          _RenameDialog(initial: displayMeetingTitle(meeting.title)),
    );
    if (title == null) return;
    await ref.read(meetingActionsProvider(meeting.id)).renameMeeting(title);
  }

  Future<void> _confirmDelete(BuildContext context, WidgetRef ref) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('حذف جلسه'),
        content: Text(
          '«${displayMeetingTitle(meeting.title)}» به همراه فایل صوتی، متن و '
          'صورت‌جلسه از این گوشی حذف شود؟'
          // A 'local' meeting never reached any server, so there is no copy to
          // speak of; the organization's copy (if any) stays in its panel.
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
    if (confirmed != true) return;
    // Leave the screen first so it never rebuilds for a meeting that is gone.
    if (context.mounted && context.canPop()) context.pop();
    await ref.read(meetingActionsProvider(meeting.id)).deleteMeeting();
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
      title: const Text('ویرایش عنوان جلسه'),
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

/// A dismissible hint floating just above the transcript save row.
class _FloatingNotice extends StatelessWidget {
  const _FloatingNotice({
    required this.message,
    required this.onClose,
    this.actionLabel,
    this.onAction,
  });

  final String message;
  final String? actionLabel;
  final VoidCallback? onAction;
  final VoidCallback onClose;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.fromLTRB(12, 8, 12, 0),
      child: Material(
        elevation: 4,
        borderRadius: BorderRadius.circular(12),
        color: colors.selected,
        child: Padding(
          padding: const EdgeInsetsDirectional.fromSTEB(10, 8, 4, 8),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Padding(
                padding: const EdgeInsets.only(top: 2),
                child: Icon(
                  Icons.info_outline,
                  size: 18,
                  color: colors.primary,
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(message, style: theme.textTheme.bodySmall),
                    if (actionLabel != null)
                      TextButton(
                        onPressed: onAction,
                        child: Text(actionLabel!),
                      ),
                  ],
                ),
              ),
              IconButton(
                tooltip: 'بستن',
                visualDensity: VisualDensity.compact,
                icon: const Icon(Icons.close, size: 18),
                onPressed: onClose,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _MeetingAnalysisStatus extends ConsumerStatefulWidget {
  const _MeetingAnalysisStatus({required this.meeting});

  final Meeting meeting;

  @override
  ConsumerState<_MeetingAnalysisStatus> createState() =>
      _MeetingAnalysisStatusState();
}

class _MeetingAnalysisStatusState
    extends ConsumerState<_MeetingAnalysisStatus> {
  Timer? _poll;

  @override
  void dispose() {
    _poll?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final meeting = widget.meeting;
    final labels = <String>[
      if (meeting.analyzingSpeakers) 'در حال تحلیل گویندگان',
      if (meeting.status == MeetingStatus.uploading) 'در حال ارسال جلسه',
      if (meeting.audioRetrySubmitted) 'در حال آماده‌سازی صدا در صداسنج',
    ];
    final remote = meeting.remoteMeetingId;
    if (remote != null) {
      final org = meeting.workspace == kWorkspaceOrg;
      final minutes = org
          ? orgMeetingMinutesProvider(remote)
          : meetingMinutesProvider(remote);
      final docs = org
          ? orgMeetingDocumentsProvider(remote)
          : meetingDocumentsProvider(remote);
      final result = ref.watch(minutes).value;
      final documents = ref.watch(docs).value ?? const <DocumentInfo>[];
      if (result?.processing ?? false) {
        labels.add(result?.progressDetail ?? 'در حال پردازش جلسه');
      } else if (result?.stopped ?? false) {
        labels.add('پردازش جلسه متوقف شد');
      }
      if (documents.any((doc) => doc.inProgress)) {
        labels.add('در حال ساخت سند');
      }
      if ((result?.processing ?? false) ||
          meeting.status == MeetingStatus.processing ||
          documents.any((doc) => doc.inProgress)) {
        _poll ??= Timer(const Duration(seconds: 15), () {
          _poll = null;
          if (!mounted ||
              widget.meeting.remoteMeetingId != remote ||
              widget.meeting.workspace != meeting.workspace) {
            return;
          }
          ref.invalidate(minutes);
          ref.invalidate(docs);
        });
      } else {
        _poll?.cancel();
        _poll = null;
      }
    } else {
      _poll?.cancel();
      _poll = null;
    }
    if (labels.isEmpty) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: Row(
        children: [
          if (meeting.analyzingSpeakers ||
              meeting.status == MeetingStatus.uploading ||
              labels.any((label) => label != 'پردازش جلسه متوقف شد'))
            const SsProcessingMark(size: 16)
          else
            const Icon(Icons.info_outline, size: 16),
          const SizedBox(width: 8),
          Expanded(child: Text(labels.join(' · '))),
        ],
      ),
    );
  }
}

class _EmptyTranscriptCard extends StatelessWidget {
  const _EmptyTranscriptCard();

  @override
  Widget build(BuildContext context) {
    return Text(
      'برای این جلسه متنی ذخیره نشده است. می‌توانید فایل صوتی را پخش کنید.',
      style: Theme.of(context).textTheme.bodySmall,
    );
  }
}

/// Who was present, as chosen before recording, with how much each person
/// spoke once speakers are identified. Only shown when somebody was chosen.
class _AttendeesTab extends StatelessWidget {
  const _AttendeesTab({required this.attendees, required this.segments});

  final List<Attendee> attendees;
  final List<Segment> segments;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        for (final a in attendees) ...[
          _tile(context, theme, a),
          const SizedBox(height: 8),
        ],
      ],
    );
  }

  Widget _tile(BuildContext context, ThemeData theme, Attendee a) {
    var lines = 0;
    var spokenMs = 0;
    for (final s in segments) {
      if (s.speakerPersonId == a.personId ||
          (s.speakerPersonId == null && s.speaker == a.name)) {
        lines++;
        spokenMs += s.endMs - s.startMs;
      }
    }
    return SsCard(
      ripple: true,
      onTap: () => context.push('/people/${a.personId}'),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(a.name, style: theme.textTheme.titleSmall),
                const SizedBox(height: 4),
                Wrap(
                  spacing: 6,
                  runSpacing: 4,
                  children: [
                    if (lines > 0) ...[
                      SsBadge(
                        '${toPersianDigits('$lines')} خط',
                        color: SsColors.of(context).primary,
                      ),
                      SsBadge(
                        'مدت صحبت ${formatDuration(Duration(milliseconds: spokenMs))}',
                        color: SsColors.of(context).neutral,
                      ),
                    ] else
                      SsBadge(
                        'صحبتی ثبت نشده',
                        color: SsColors.of(context).neutral,
                      ),
                  ],
                ),
              ],
            ),
          ),
          const Icon(Icons.chevron_right),
        ],
      ),
    );
  }
}
