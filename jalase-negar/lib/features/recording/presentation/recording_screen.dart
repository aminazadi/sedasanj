import 'dart:async';
import '../../../core/speaker/speaker_matcher.dart';
import 'channel_owner_sheet.dart';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../core/providers.dart';
import '../../../app/widgets/ss_toast.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/utils/format.dart';
import '../../meetings/data/attendee.dart';
import '../../meetings/presentation/meeting_type_picker_sheet.dart';
import '../../onboarding/tour_overlay.dart';
import '../../people/application/people_providers.dart';
import '../../people/presentation/attendee_picker_sheet.dart';
import '../../onboarding/tour_step.dart';
import '../../catalog/application/catalog_providers.dart';
import '../application/live_transcript_session.dart';
import '../application/live_engine_provider.dart';
import '../../upload/upload_controller.dart';
import '../application/pending_attendees.dart';
import '../application/pending_meeting_type.dart';
import '../application/recorder_controller.dart';
import 'live_voice_stage.dart';
import 'meeting_illustration.dart';
import 'recording_start_sound.dart';
import 'recording_tour.dart';
import 'send_recording_dialog.dart';

class RecordingScreen extends ConsumerStatefulWidget {
  const RecordingScreen({super.key, this.liveTranscript, this.showTour = true});

  /// Replaces the live typing caption (previews and tests).
  final Widget? liveTranscript;

  /// Shows the first-run tour of this page (tests turn it off).
  final bool showTour;

  @override
  ConsumerState<RecordingScreen> createState() => _RecordingScreenState();
}

class _RecordingScreenState extends ConsumerState<RecordingScreen> {
  static const _controlsHeight = 132.0;
  late final AppLifecycleListener _lifecycle;
  RecordingStartSound? _startSound;
  Timer? _countdownTimer;
  int? _secondsRemaining;
  bool _openingMicrophone = false;
  // Whether the live caption is shown; it starts hidden so the stage stays
  // calm. Hiding it is display-only, the transcript is still recognized and
  // saved.
  bool _showLiveText = false;
  // Attendees chosen before recording, kept after the pending provider is
  // cleared so the speaker picker can group them at the top.
  Set<String> _attendeeIds = const {};
  final _tourSetupKey = GlobalKey();
  final _tourStartKey = GlobalKey();
  final _tourOrbKey = GlobalKey();
  final _tourLiveTextKey = GlobalKey();
  final _tourSpeakerKey = GlobalKey();
  final _tourMuteKey = GlobalKey();
  final _tourPauseKey = GlobalKey();
  final _tourStopKey = GlobalKey();
  final _tourHostKey = GlobalKey();
  bool _tourVisible = false;
  bool _tourPrompted = false;

  bool get _preparing => _startSound != null || _openingMicrophone;

  @override
  void initState() {
    super.initState();
    _lifecycle = AppLifecycleListener(onInactive: _cancelPreparation);
  }

  @override
  void dispose() {
    _lifecycle.dispose();
    _countdownTimer?.cancel();
    final sound = _startSound;
    if (sound != null) unawaited(sound.close());
    super.dispose();
  }

  void _prepare() {
    if (_preparing) return;
    setState(() => _startSound = ref.read(recordingStartSoundProvider)());
  }

  /// One microphone, one person: assign (or clear) the owner of the input.
  Future<void> _pickPerson() async {
    final controller = ref.read(recorderControllerProvider.notifier);
    final choice = await showChannelOwnerPicker(
      context,
      channelLabel: 'میکروفون',
      currentPersonId: controller.channelOwners.value[0]?.personId,
      preferredPersonIds: _attendeeIds,
    );
    if (choice == null || !mounted) return;
    final person = choice.person;
    controller.assignChannel(
      0,
      person == null
          ? null
          : SpeakerIdentity(
              name: person.name,
              personId: person.clientId,
              confidence: 100,
            ),
    );
  }

  /// Mute or unmute every input the current recording has. With the usual
  /// single microphone this is channel 0; if the phone exposes more than one
  /// they are kept in sync so the button never silences only half a mix.
  void _toggleMute() {
    final controller = ref.read(recorderControllerProvider.notifier);
    final count = controller.channelWaveforms.value.length;
    final channels = [for (var i = 0; i < (count == 0 ? 1 : count); i++) i];
    final muted = controller.mutedChannels.value;
    final mute = !channels.every(muted.contains);
    for (final channel in channels) {
      if (muted.contains(channel) != mute) {
        controller.toggleChannelMute(channel);
      }
    }
  }

  void _toggleLiveText() => setState(() => _showLiveText = !_showLiveText);

  void _startTour() {
    setState(() {
      _tourPrompted = true;
      _tourVisible = true;
    });
  }

  void _onRecordingStarted() {
    if (!widget.showTour || _tourPrompted) return;
    _tourPrompted = true;
    unawaited(_maybeShowTour());
  }

  Future<void> _maybeShowTour() async {
    var seen = true;
    try {
      final db = await ref.read(appDatabaseProvider.future);
      seen = await db.getSetting('recording_tour_v2_seen') == '1';
    } catch (_) {
      return;
    }
    if (!mounted || seen) return;
    await Future<void>.delayed(const Duration(milliseconds: 900));
    if (!mounted) return;
    setState(() => _tourVisible = true);
  }

  void _finishRecordingTour() {
    if (!_tourVisible) return;
    setState(() => _tourVisible = false);
    unawaited(_rememberRecordingTour());
  }

  Future<void> _rememberRecordingTour() async {
    try {
      final db = await ref.read(appDatabaseProvider.future);
      await db.setSetting('recording_tour_v2_seen', '1');
    } catch (_) {
      // The tour is a nicety; a storage failure must never disturb a recording.
    }
  }

  List<RecordingTourStep> _tourSteps(bool active) => active
      ? [
          RecordingTourStep(
            target: _tourOrbKey,
            icon: Icons.graphic_eq_rounded,
            title: 'موج صدا',
            spotInset: 30,
            body:
                'این میله‌ها با صدای شما بالا و پایین می‌روند؛ هرچه بلندتر '
                'صحبت کنید، بلندتر و پرشتاب‌تر می‌شوند.',
          ),
          RecordingTourStep(
            target: _tourLiveTextKey,
            icon: Icons.subtitles_rounded,
            title: 'متن زنده',
            body:
                'متن زنده به‌طور پیش‌فرض پنهان است؛ با این دکمه نمایش داده '
                'می‌شود و با زدن دوباره پنهان می‌شود. متن کامل در جلسه '
                'می‌ماند، حتی وقتی پنهان است.',
          ),
          RecordingTourStep(
            target: _tourSpeakerKey,
            icon: Icons.person_outline_rounded,
            title: 'صاحب سخن',
            body:
                'میکروفون را به کسی که صحبت می‌کند نسبت دهید؛ خطوط او با '
                'همان نام ثبت می‌شود.',
          ),
          RecordingTourStep(
            target: _tourMuteKey,
            icon: Icons.mic_off_rounded,
            title: 'سکوت',
            body:
                'برای بی‌صدا کردن میکروفون بزنید؛ دوباره بزنید تا صدا '
                'برگردد.',
          ),
          RecordingTourStep(
            target: _tourPauseKey,
            icon: Icons.pause_rounded,
            title: 'توقف موقت',
            body: 'ضبط را نگه می‌دارد؛ دوباره بزنید تا ادامه پیدا کند.',
          ),
          RecordingTourStep(
            target: _tourStopKey,
            icon: Icons.stop_rounded,
            title: 'پایان',
            body: 'ضبط را تمام و جلسه را ذخیره می‌کند.',
          ),
        ]
      : [
          RecordingTourStep(
            target: _tourSetupKey,
            icon: Icons.checklist_rounded,
            title: 'آمادهٔ جلسه',
            body:
                'حاضران و نوع خروجی را از این کارت انتخاب کنید؛ هنگام ضبط '
                'این بخش پنهان می‌شود.',
          ),
          RecordingTourStep(
            target: _tourStartKey,
            icon: Icons.mic_rounded,
            title: 'شروع ضبط',
            body:
                'برای شروع، این دکمه را بزنید؛ پس از شمارش ۳، ۲، ۱ ضبط '
                'آغاز می‌شود.',
          ),
        ];

  void _cancelPreparation() {
    final sound = _startSound;
    if (sound == null) return;
    _countdownTimer?.cancel();
    setState(() {
      _startSound = null;
      _secondsRemaining = null;
    });
    unawaited(sound.close());
  }

  void _beginCountdown() {
    final sound = _startSound;
    if (sound == null) return;

    void showSecond(int seconds) {
      setState(() => _secondsRemaining = seconds);
      unawaited(sound.play());
    }

    var seconds = 3;
    showSecond(seconds);
    _countdownTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      seconds--;
      if (seconds > 0) {
        showSecond(seconds);
      } else {
        timer.cancel();
        unawaited(_openMicrophone(sound));
      }
    });
  }

  Future<void> _openMicrophone(RecordingStartSound sound) async {
    setState(() => _secondsRemaining = 0);
    await sound.playFinal();
    await sound.close();
    if (!mounted || !identical(_startSound, sound)) return;

    setState(() {
      _startSound = null;
      _secondsRemaining = null;
      _openingMicrophone = true;
    });
    try {
      final chosen = ref.read(pendingAttendeesProvider);
      final people = ref.read(peopleProvider).value ?? const [];
      final attendees = [
        for (final p in people)
          if (chosen.contains(p.clientId))
            Attendee(personId: p.clientId, name: p.name),
      ];
      _attendeeIds = {...chosen};
      final meetingType = ref.read(pendingMeetingTypeProvider);
      await ref
          .read(recorderControllerProvider.notifier)
          .start(
            attendees: attendees,
            outputTypeCode: meetingType.code,
            outputTypeInputValues: meetingType.values,
          );
      ref.read(pendingAttendeesProvider.notifier).clear();
      ref.read(pendingMeetingTypeProvider.notifier).clear();
    } finally {
      if (mounted) setState(() => _openingMicrophone = false);
    }
  }

  Future<void> _chooseSend(String meetingId) async {
    final ask = await ref.read(askSendAfterRecordingProvider.future);
    var send = await ref.read(sendTranscriptEnabledProvider.future);
    if (!mounted) return;
    if (ask) {
      final choice = await showDialog<SendRecordingChoice>(
        context: context,
        barrierDismissible: false,
        builder: (context) => const SendRecordingDialog(),
      );
      send = choice?.send ?? false;
      if (choice?.remember == true) {
        await ref.read(sendTranscriptEnabledProvider.notifier).set(send);
        await ref.read(askSendAfterRecordingProvider.notifier).set(false);
      }
    }
    if (ask) {
      final repo = await ref.read(meetingRepositoryProvider.future);
      await repo.setSendText(meetingId, send);
    }
    if (send) unawaited(ref.read(uploadQueueProvider.notifier).kick());
    if (mounted) context.pushReplacement('/meeting/$meetingId');
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(recorderControllerProvider);
    final controller = ref.read(recorderControllerProvider.notifier);

    ref.listen(recorderControllerProvider, (previous, next) {
      if (next.error != null && next.error != previous?.error) {
        SsToastHost.show(context, next.error!);
      }
      final meetingId = next.savedMeetingId;
      if (meetingId != null && meetingId != previous?.savedMeetingId) {
        unawaited(_chooseSend(meetingId));
      }
      if (next.status == RecorderStatus.recording &&
          previous?.status != RecorderStatus.recording) {
        _onRecordingStarted();
      }
    });

    final isRecording = state.status == RecorderStatus.recording;
    final isPaused = state.status == RecorderStatus.paused;
    final isSaving = state.status == RecorderStatus.saving;

    final isActive = isRecording || isPaused || isSaving;

    return PopScope(
      canPop: !isActive && !_openingMicrophone,
      onPopInvokedWithResult: (didPop, _) async {
        if (didPop) {
          _cancelPreparation();
          return;
        }
        if (!isActive || isSaving) return;
        final leave = await showDialog<String>(
          context: context,
          builder: (context) => AlertDialog(
            title: const Text('توقف ضبط؟'),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text(
                  'ضبط در جریان است. با خروج، ضبط متوقف و جلسه ذخیره می‌شود.',
                ),
                const SizedBox(height: 18),
                Row(
                  children: [
                    Expanded(
                      child: OutlinedButton(
                        onPressed: () => Navigator.pop(context, 'continue'),
                        child: const Text('ادامه ضبط'),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: TextButton(
                        style: TextButton.styleFrom(
                          foregroundColor: SsColors.of(context).danger,
                        ),
                        onPressed: () => Navigator.pop(context, 'discard'),
                        child: const Text('حذف'),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                FilledButton(
                  onPressed: () => Navigator.pop(context, 'save'),
                  child: const Text('توقف و ذخیره'),
                ),
              ],
            ),
            actions: const [],
          ),
        );
        if (leave == 'save') await controller.stop();
        if (leave == 'discard') {
          if (!context.mounted) return;
          final sure = await showDialog<bool>(
            context: context,
            builder: (context) => AlertDialog(
              title: const Text('حذف این ضبط؟'),
              content: const Text(
                'ضبط و متن آن برای همیشه پاک می‌شود و برگشتی ندارد.',
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.pop(context, false),
                  child: const Text('انصراف'),
                ),
                FilledButton(
                  style: FilledButton.styleFrom(
                    backgroundColor: SsColors.of(context).danger,
                  ),
                  onPressed: () => Navigator.pop(context, true),
                  child: const Text('حذف'),
                ),
              ],
            ),
          );
          if (sure == true) {
            await controller.stopAndDiscard();
            if (!context.mounted) return;
            if (context.canPop()) {
              context.pop();
            } else {
              context.go('/');
            }
          }
        }
      },
      child: Scaffold(
        appBar: SsAppBar(
          title: const Text('ضبط جلسه'),
          actions: [
            if (isActive)
              _HeaderTimer(
                elapsed: state.elapsed,
                status: state.status,
                interrupted: state.interrupted,
              ),
            IconButton(
              tooltip: 'راهنمای صفحه',
              icon: const Icon(Icons.help_outline_rounded),
              onPressed: _startTour,
            ),
          ],
        ),
        body: SafeArea(
          child: Padding(
            // The live stage sits right under the app bar; the extra top
            // padding is only needed by the setup page above the illustration.
            // The live stage is full-bleed so its aurora reaches the screen
            // edges; only the setup page keeps the side and top gutters.
            padding: EdgeInsets.fromLTRB(
              isActive ? 0 : 16,
              isActive ? 0 : 16,
              isActive ? 0 : 16,
              12,
            ),
            child: Stack(
              key: _tourHostKey,
              fit: StackFit.expand,
              children: [
                Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Expanded(
                      child: isActive
                          ? LiveVoiceStage(
                              status: state.status,
                              interrupted: state.interrupted,
                              live: controller.live,
                              waveform: controller.waveform,
                              showCaption: _showLiveText,
                              captionOverride: widget.liveTranscript,
                              orbKey: _tourOrbKey,
                            )
                          : const SizedBox.expand(),
                    ),
                    if (isActive) ...[
                      if (state.interrupted || isPaused || isSaving)
                        Padding(
                          padding: const EdgeInsets.fromLTRB(16, 0, 16, 6),
                          child: Text(
                            isSaving
                                ? 'در حال ذخیرهٔ جلسه، لطفاً صبر کنید…'
                                : isPaused
                                ? 'ضبط موقتاً متوقف است'
                                : 'ضبط توسط سیستم موقتاً متوقف شد و خودکار ادامه می‌یابد.',
                            textAlign: TextAlign.center,
                            style: Theme.of(context).textTheme.bodySmall,
                          ),
                        ),
                      ValueListenableBuilder<String?>(
                        valueListenable: controller.channelNotice,
                        builder: (context, notice, _) => notice == null
                            ? const SizedBox.shrink()
                            : Padding(
                                padding: const EdgeInsets.fromLTRB(
                                  16,
                                  0,
                                  16,
                                  6,
                                ),
                                child: Text(
                                  notice,
                                  textAlign: TextAlign.center,
                                  style: Theme.of(context).textTheme.bodySmall,
                                ),
                              ),
                      ),
                      ValueListenableBuilder<LiveTranscriptState>(
                        valueListenable: controller.live,
                        builder: (context, live, _) {
                          final note = live.note;
                          if (note == null) return const SizedBox.shrink();
                          return _StageNote(
                            note: note,
                            color: live.phase == LivePhase.failed
                                ? SsColors.of(context).danger
                                : SsColors.of(context).warning,
                          );
                        },
                      ),
                    ],
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 16),
                      child: SizedBox(
                        height: _controlsHeight,
                        child: Center(
                          child: switch (state.status) {
                            RecorderStatus.idle when _preparing =>
                              _openingMicrophone
                                  ? const SsProcessingMark(size: 30)
                                  : const SizedBox.shrink(),
                            RecorderStatus.idle => KeyedSubtree(
                              key: _tourStartKey,
                              child: _ControlColumn(
                                label: 'شروع ضبط',
                                child: TourTarget(
                                  step: TourStep.recording,
                                  child: SsDiamondButton(
                                    pulse: true,
                                    half: 38,
                                    // Same hand-drawn glyph as the bottom nav
                                    // bar's floating record button, since both
                                    // represent the same "start recording"
                                    // action.
                                    glyphBuilder: (color, size) =>
                                        SsMicGlyph(color: color, size: size),
                                    onTap: _prepare,
                                  ),
                                ),
                              ),
                            ),
                            RecorderStatus.saving => const Column(
                              mainAxisSize: MainAxisSize.min,
                              children: [SsProcessingMark(size: 30)],
                            ),
                            _ => Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Expanded(
                                  child: KeyedSubtree(
                                    key: _tourSpeakerKey,
                                    child: _ControlColumn(
                                      label: 'صاحب سخن',
                                      compact: true,
                                      child: SsDiamondButton(
                                        half: 27,
                                        icon: Icons.person_outline_rounded,
                                        outlined: true,
                                        onTap: _pickPerson,
                                      ),
                                    ),
                                  ),
                                ),
                                Expanded(
                                  child: ValueListenableBuilder<Set<int>>(
                                    valueListenable: controller.mutedChannels,
                                    builder: (context, muted, _) {
                                      final isMuted = muted.isNotEmpty;
                                      return KeyedSubtree(
                                        key: _tourMuteKey,
                                        child: _ControlColumn(
                                          label: 'سکوت',
                                          compact: true,
                                          child: SsDiamondButton(
                                            half: 27,
                                            icon: isMuted
                                                ? Icons.mic_off_rounded
                                                : Icons.mic_none_rounded,
                                            outlined: true,
                                            danger: isMuted,
                                            onTap: _toggleMute,
                                          ),
                                        ),
                                      );
                                    },
                                  ),
                                ),
                                Expanded(
                                  child: KeyedSubtree(
                                    key: _tourLiveTextKey,
                                    child: _ControlColumn(
                                      label: 'متن زنده',
                                      compact: true,
                                      child: SsDiamondButton(
                                        half: 27,
                                        icon: _showLiveText
                                            ? Icons.subtitles_rounded
                                            : Icons.subtitles_off_rounded,
                                        outlined: true,
                                        onTap: _toggleLiveText,
                                      ),
                                    ),
                                  ),
                                ),
                                Expanded(
                                  child: KeyedSubtree(
                                    key: _tourPauseKey,
                                    child: _ControlColumn(
                                      label: isRecording
                                          ? 'توقف موقت'
                                          : 'ادامه',
                                      compact: true,
                                      child: SsDiamondButton(
                                        half: 27,
                                        icon: isRecording
                                            ? Icons.pause
                                            : Icons.play_arrow,
                                        outlined: true,
                                        onTap: isRecording
                                            ? controller.pause
                                            : controller.resume,
                                      ),
                                    ),
                                  ),
                                ),
                                Expanded(
                                  child: KeyedSubtree(
                                    key: _tourStopKey,
                                    child: _ControlColumn(
                                      label: 'پایان',
                                      compact: true,
                                      child: SsDiamondButton(
                                        half: 27,
                                        icon: Icons.stop,
                                        danger: true,
                                        onTap: controller.stop,
                                      ),
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          },
                        ),
                      ),
                    ),
                  ],
                ),
                Positioned.fill(
                  bottom: _controlsHeight,
                  child: IgnorePointer(
                    ignoring: isActive,
                    child: ExcludeSemantics(
                      excluding: isActive,
                      child: _RecordingPreview(
                        dispersed: _preparing || isActive,
                        secondsRemaining: _secondsRemaining,
                        onDispersed: _beginCountdown,
                        setupKey: _tourSetupKey,
                      ),
                    ),
                  ),
                ),
                if (_tourVisible)
                  Positioned.fill(
                    child: RecordingTourOverlay(
                      hostKey: _tourHostKey,
                      steps: _tourSteps(isActive),
                      onDone: _finishRecordingTour,
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _RecordingPreview extends StatelessWidget {
  const _RecordingPreview({
    required this.dispersed,
    required this.secondsRemaining,
    required this.onDispersed,
    this.setupKey,
  });

  final bool dispersed;
  final int? secondsRemaining;
  final VoidCallback onDispersed;
  final Key? setupKey;

  @override
  Widget build(BuildContext context) {
    return Stack(
      fit: StackFit.expand,
      children: [
        _buildIllustration(context),
        if (secondsRemaining == 0)
          Center(
            child: Semantics(
              liveRegion: true,
              child: Text(
                'آمادهٔ ضبط…',
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.headlineSmall,
              ),
            ),
          )
        else if (secondsRemaining case final seconds?)
          Center(child: _CountdownNumber(seconds: seconds)),
      ],
    );
  }

  Widget _buildIllustration(BuildContext context) {
    return Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        Flexible(
          child: Padding(
            padding: const EdgeInsets.only(bottom: 20),
            child: IgnorePointer(
              child: MeetingIllustration(
                dispersed: dispersed,
                onDispersed: onDispersed,
              ),
            ),
          ),
        ),
        Visibility.maintain(
          visible: !dispersed,
          child: Column(
            children: [
              Text(
                'قبل از شروع جلسه لطفا موارد زیر را مشخص کنید',
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.bodySmall,
              ),
              const SizedBox(height: 14),
              KeyedSubtree(
                key: setupKey,
                child: const SizedBox(
                  width: double.infinity,
                  child: _SetupSteps(),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class _CountdownNumber extends StatelessWidget {
  const _CountdownNumber({required this.seconds});

  final int seconds;

  @override
  Widget build(BuildContext context) {
    final digit = toPersianDigits('$seconds');
    return Semantics(
      liveRegion: true,
      label: 'شروع ضبط تا $digit ثانیهٔ دیگر',
      excludeSemantics: true,
      child: TweenAnimationBuilder<double>(
        key: ValueKey(seconds),
        duration: MediaQuery.disableAnimationsOf(context)
            ? Duration.zero
            : const Duration(milliseconds: 220),
        curve: Curves.easeOutCubic,
        tween: Tween(begin: 0.35, end: 1),
        builder: (context, opacity, child) => Opacity(
          opacity: opacity,
          child: Transform.scale(scale: 0.9 + 0.1 * opacity, child: child),
        ),
        child: Text(
          digit,
          key: const Key('countdown-digit'),
          style: Theme.of(context).textTheme.displayLarge?.copyWith(
            color: SsColors.of(context).primary,
            fontSize: 96,
            fontWeight: FontWeight.w700,
          ),
        ),
      ),
    );
  }
}

/// Compact recording clock shown in the app bar, opposite the title, while a
/// recording is running or paused. The dot pulses with the session.
class _HeaderTimer extends StatefulWidget {
  const _HeaderTimer({
    required this.elapsed,
    required this.status,
    required this.interrupted,
  });

  final Duration elapsed;
  final RecorderStatus status;
  final bool interrupted;

  @override
  State<_HeaderTimer> createState() => _HeaderTimerState();
}

class _HeaderTimerState extends State<_HeaderTimer>
    with SingleTickerProviderStateMixin {
  late final AnimationController _blink = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1200),
  );
  bool _reduce = false;

  bool get _live =>
      widget.status == RecorderStatus.recording && !widget.interrupted;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _reduce = MediaQuery.disableAnimationsOf(context);
    _sync();
  }

  @override
  void didUpdateWidget(_HeaderTimer oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.status != widget.status ||
        oldWidget.interrupted != widget.interrupted) {
      _sync();
    }
  }

  void _sync() {
    if (_live && !_reduce) {
      if (!_blink.isAnimating) _blink.repeat(reverse: true);
    } else {
      _blink.stop();
      _blink.value = 1;
    }
  }

  @override
  void dispose() {
    _blink.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final saving = widget.status == RecorderStatus.saving;
    final color = widget.interrupted
        ? colors.warning
        : _live
        ? colors.danger
        : colors.neutral;
    return Semantics(
      label: 'زمان ضبط ${formatDuration(widget.elapsed)}',
      excludeSemantics: true,
      child: Container(
        margin: const EdgeInsetsDirectional.only(start: 4),
        padding: const EdgeInsetsDirectional.fromSTEB(9, 5, 10, 5),
        decoration: BoxDecoration(
          color: colors.canvas.withValues(alpha: 0.72),
          borderRadius: BorderRadius.circular(999),
          border: Border.all(color: colors.line),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (saving)
              SsProcessingMark(size: 13)
            else
              AnimatedBuilder(
                animation: _blink,
                builder: (context, _) => Container(
                  width: 7,
                  height: 7,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: color.withValues(
                      alpha: _live ? 0.35 + 0.65 * _blink.value : 1,
                    ),
                    boxShadow: _live
                        ? [
                            BoxShadow(
                              color: color.withValues(alpha: 0.35),
                              blurRadius: 6,
                            ),
                          ]
                        : null,
                  ),
                ),
              ),
            const SizedBox(width: 6),
            Text(
              formatDuration(widget.elapsed),
              textDirection: TextDirection.ltr,
              style: TextStyle(
                fontFamily: 'YekanBakh',
                fontSize: 12.5,
                fontWeight: FontWeight.w600,
                fontFeatures: const [FontFeature.tabularFigures()],
                color: _live ? colors.ink : colors.neutral,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// A longer live-transcription note (missing models, a lagging decoder) in a
/// soft rounded banner above the channel dock, so it is readable without
/// taking over the stage.
class _StageNote extends StatelessWidget {
  const _StageNote({required this.note, required this.color});

  final String note;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.fromLTRB(16, 0, 16, 6),
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.07),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withValues(alpha: 0.22)),
      ),
      child: Text(
        note,
        textAlign: TextAlign.center,
        maxLines: 3,
        overflow: TextOverflow.ellipsis,
        style: Theme.of(context).textTheme.bodySmall?.copyWith(
          color: color,
          fontSize: 11,
          height: 1.6,
        ),
      ),
    );
  }
}

class _ControlColumn extends StatelessWidget {
  const _ControlColumn({
    required this.label,
    required this.child,
    this.compact = false,
  });

  final String label;
  final Widget child;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        child,
        const SizedBox(height: 8),
        Text(
          label,
          maxLines: 1,
          softWrap: false,
          style: TextStyle(
            fontFamily: 'YekanBakh',
            fontSize: compact ? 10.5 : 12,
            fontWeight: FontWeight.w600,
            color: SsColors.of(context).ink,
          ),
        ),
      ],
    );
  }
}

/// Two steps between the ready-to-record instructions and the mic button:
/// who's in the meeting, and which category it will be converted into.
class _SetupSteps extends ConsumerWidget {
  const _SetupSteps();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final chosen = ref.watch(pendingAttendeesProvider);
    final people = ref.watch(peopleProvider).value ?? const [];
    final names = {for (final p in people) p.clientId: p.name};

    final meetingType = ref.watch(pendingMeetingTypeProvider);
    final typesAsync = ref.watch(meetingTypesProvider);
    final types = typesAsync.value ?? const [];
    // A failed load used to fall back silently to the default label, which hid
    // why the admin's categories were missing. Say so instead.
    final typeLoadFailed = typesAsync.hasError && types.isEmpty;
    final typeTitle = typeLoadFailed
        ? 'دسته‌ها دریافت نشدند؛ برای باز کردن فهرست ضربه بزنید'
        : [
                for (final t in types)
                  if (t.code == meetingType.code) t.title,
              ].firstOrNull ??
              'صورت جلسه عمومی';

    Future<void> pickAttendees() async {
      final result = await showAttendeePicker(context, selected: chosen);
      if (result != null) {
        ref.read(pendingAttendeesProvider.notifier).set(result);
      }
    }

    Future<void> pickType() async {
      ref.invalidate(meetingTypesProvider);
      final result = await showMeetingTypePicker(context, initial: meetingType);
      if (result != null) {
        ref.read(pendingMeetingTypeProvider.notifier).set(result);
      }
    }

    return TourTarget(
      step: TourStep.setup,
      child: SsCard(
        padding: EdgeInsets.zero,
        elevated: true,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            _StepTile(
              title: 'حاضران جلسه',
              subtitle: chosen.isEmpty
                  ? 'برای افزودن حاضران ضربه بزنید'
                  : '${toPersianDigits('${chosen.length}')} نفر: '
                        '${chosen.map((id) => names[id] ?? 'فرد حذف‌شده').join('، ')}',
              onTap: pickAttendees,
            ),
            Padding(
              padding: const EdgeInsetsDirectional.only(start: 16, end: 16),
              child: Divider(height: 1, color: SsColors.of(context).line),
            ),
            _StepTile(
              title: 'نوع خروجی درخواستی',
              subtitle: typeTitle,
              onTap: pickType,
            ),
          ],
        ),
      ),
    );
  }
}

class _StepTile extends StatelessWidget {
  const _StepTile({
    required this.title,
    required this.subtitle,
    required this.onTap,
  });

  final String title;
  final String subtitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return InkWell(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    title,
                    style: theme.textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    subtitle,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: theme.textTheme.bodySmall,
                  ),
                ],
              ),
            ),
            const SizedBox(width: 4),
            Icon(
              Icons.chevron_right_rounded,
              color: SsColors.of(context).neutral,
              size: 22,
            ),
          ],
        ),
      ),
    );
  }
}
