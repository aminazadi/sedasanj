import 'dart:async';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:jalase_negar/features/meetings/data/attendee.dart';
import 'package:jalase_negar/features/meetings/data/meeting.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/app/widgets/ss_toast.dart';
import 'package:jalase_negar/app/widgets/ss_widgets.dart';
import 'package:jalase_negar/core/audio/wav.dart';
import 'package:jalase_negar/core/utils/format.dart';
import 'package:jalase_negar/features/people/application/people_providers.dart';
import 'package:jalase_negar/features/people/data/person.dart';
import 'package:jalase_negar/features/recording/application/live_audio_waveform.dart';
import 'package:jalase_negar/features/recording/application/live_engine_provider.dart';
import 'package:jalase_negar/features/recording/application/live_transcript_session.dart';
import 'package:jalase_negar/features/recording/application/recorder_controller.dart';
import 'package:jalase_negar/features/recording/presentation/live_transcript_panel.dart';
import 'package:jalase_negar/features/recording/presentation/live_voice_stage.dart';
import 'package:jalase_negar/features/recording/presentation/meeting_illustration.dart';
import 'package:jalase_negar/features/recording/presentation/recording_screen.dart';
import 'package:jalase_negar/features/recording/presentation/recording_start_sound.dart';
import 'package:jalase_negar/features/recording/presentation/voice_orb.dart';

const _transcript = Key('transcript');
const _listeningStatus = 'دارم گوش می‌دهم…';

/// Matches the always-on status line by its accessibility label, which is the
/// whole sentence even while the typing effect is still revealing it.
Finder _statusText(String text) => find.byWidgetPredicate(
  (widget) => widget is Semantics && widget.properties.label == text,
);
const _elapsed = Duration(seconds: 13);
const _finalCueDuration = Duration(milliseconds: 800);

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  test('waveform measures PCM windows across packet boundaries', () {
    final wave = LiveAudioWaveform(sampleRate: kRecordSampleRate);
    addTearDown(wave.dispose);
    const samples = kRecordSampleRate ~/ 50;
    const count = LiveAudioWaveform.barCount;
    final pcm = ByteData(samples * 4);
    for (var i = 0; i < samples; i++) {
      pcm.setInt16(i * 2, i.isEven ? -4096 : 4096, Endian.little);
    }

    var updates = 0;
    wave.addListener(() => updates++);
    final bytes = pcm.buffer.asUint8List();
    wave.addPcm(Uint8List.sublistView(bytes, 0, 17));
    expect(updates, 0);

    wave.addPcm(Uint8List.sublistView(bytes, 17));
    expect(updates, 1);
    expect(
      wave.amplitudeAt(count - 2),
      closeTo(LiveAudioWaveform.barFor(0.125), 0.0001),
    );
    expect(wave.amplitudeAt(count - 1), 0);
    wave.clear();
    expect(wave.amplitudeAt(count - 2), 0);
  });

  test('waveform bars follow dBFS and report clipping', () {
    expect(LiveAudioWaveform.barFor(0), 0);
    expect(LiveAudioWaveform.barFor(0.0005), 0); // below -60 dBFS
    expect(LiveAudioWaveform.barFor(1), 1);
    // Speech around -30 dBFS sits mid-height instead of filling the bar.
    expect(LiveAudioWaveform.barFor(0.0316), closeTo(0.5, 0.01));
    final wave = LiveAudioWaveform(sampleRate: kRecordSampleRate);
    addTearDown(wave.dispose);
    final pcm = ByteData(4)
      ..setInt16(0, 100, Endian.little)
      ..setInt16(2, -32768, Endian.little);
    wave.addPcm(pcm.buffer.asUint8List());
    expect(wave.clipped, isTrue);
    wave.clear();
    expect(wave.clipped, isFalse);
  });

  test('the final cue is an 800 ms PCM wave', () async {
    final cue = await readWavInfo('assets/audio/countdown-final.wav');
    expect(cue.duration, _finalCueDuration);
    expect(cue.channels, 1);
  });

  testWidgets('opens the saved meeting even with a finalization warning', (
    tester,
  ) async {
    final recorder = _Recorder();
    final router = GoRouter(
      initialLocation: '/record',
      routes: [
        GoRoute(
          path: '/record',
          builder: (_, _) => const RecordingScreen(
            liveTranscript: SizedBox.expand(key: _transcript),
          ),
        ),
        GoRoute(
          path: '/meeting/:id',
          builder: (_, state) =>
              Scaffold(body: Text('جزئیات ${state.pathParameters['id']}')),
        ),
      ],
    );
    addTearDown(router.dispose);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          recorderControllerProvider.overrideWith(() => recorder),
          peopleProvider.overrideWith((_) async => _people),
          askSendAfterRecordingProvider.overrideWith(_DoNotAskToSend.new),
          sendTranscriptEnabledProvider.overrideWith(_KeepRecordingLocal.new),
        ],
        child: MaterialApp.router(
          theme: buildAppTheme(),
          routerConfig: router,
          builder: (_, child) => SsToastHost(child: child!),
        ),
      ),
    );
    recorder.update();
    await tester.pump();
    await tester.tap(find.byIcon(Icons.stop));
    await tester.pumpAndSettle();

    expect(find.text('جزئیات test-meeting'), findsOneWidget);
    expect(find.textContaining('JN-REC-0004'), findsOneWidget);
  });

  testWidgets('attendees chosen before recording are passed to the recorder', (
    tester,
  ) async {
    final (recorder, _) = await _openScreen(tester);
    expect(find.text('حاضران جلسه (اختیاری)'), findsNothing);
    expect(find.byType(SsCard), findsOneWidget);
    expect(find.text('حاضران جلسه'), findsOneWidget);
    expect(find.text('برای افزودن حاضران ضربه بزنید'), findsOneWidget);
    expect(
      tester.getRect(find.byType(SsCard)).top,
      greaterThan(
        tester
            .getRect(find.text('قبل از شروع جلسه لطفا موارد زیر را مشخص کنید'))
            .bottom,
      ),
    );

    await tester.tap(find.text('حاضران جلسه'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));
    expect(find.text('علی رضایی'), findsOneWidget);
    expect(find.text('افزودن فرد جدید'), findsOneWidget);
    await tester.tap(find.text('علی رضایی'));
    await tester.pump();
    await tester.tap(find.text('تأیید (۱ نفر)'));
    await tester.pump(const Duration(milliseconds: 500));
    expect(find.textContaining('۱ نفر: علی رضایی'), findsOneWidget);
    expect(tester.takeException(), isNull);

    await tester.tap(find.byType(SsDiamondButton));
    for (var i = 0; i < 40 && recorder.startCount == 0; i++) {
      await tester.pump(const Duration(milliseconds: 250));
    }

    expect(recorder.startCount, 1);
    expect(recorder.lastAttendees, [
      const Attendee(personId: 'p1', name: 'علی رضایی'),
    ]);
  });

  testWidgets('wind and all cues finish before the recording layout opens', (
    tester,
  ) async {
    final (recorder, sound) = await _openScreen(tester);
    final illustration = find.byType(MeetingIllustration);
    final particles = find.descendant(
      of: illustration,
      matching: find.byType(CustomPaint),
    );
    // Keyed (not a bare text lookup) since the attendees step also shows a
    // plain "۱" while no one has been added yet.
    final countdown = find.byKey(const Key('countdown-digit'));
    expect(find.byType(SvgPicture), findsOneWidget);
    expect(find.byKey(_transcript), findsNothing);

    await tester.tap(find.byType(SsDiamondButton));
    await tester.pump();
    expect(find.byType(SvgPicture), findsNothing);
    expect(particles, findsOneWidget);
    expect(countdown, findsNothing);
    expect(find.byKey(_transcript), findsNothing);
    expect(sound.playCount, 0);
    await tester.pump(const Duration(milliseconds: 450));
    expect(particles, findsOneWidget);
    await tester.pump(const Duration(milliseconds: 500));
    expect(particles, findsNothing);
    expect(countdown, findsOneWidget);
    expect(tester.widget<Text>(countdown).data, '۳');
    expect(tester.widget<Text>(countdown).style?.fontWeight, FontWeight.w700);
    expect(sound.playCount, 1);
    expect(find.byType(SsMicGlyph), findsNothing);

    for (final (digit, playCount) in [('۲', 2), ('۱', 3)]) {
      await tester.pump(const Duration(seconds: 1));
      expect(countdown, findsOneWidget);
      expect(tester.widget<Text>(countdown).data, digit);
      expect(sound.playCount, playCount);
      expect(sound.finalCount, 0);
      expect(recorder.startCount, 0);
      expect(find.byKey(_transcript), findsNothing);
    }
    await tester.pump(const Duration(milliseconds: 999));
    expect(countdown, findsOneWidget);
    expect(tester.widget<Text>(countdown).data, '۱');
    final readyText = find.text('آمادهٔ ضبط…');
    expect(readyText, findsNothing);
    expect(recorder.startCount, 0);
    final finalGate = sound.finalGate = Completer<void>();
    final closeGate = sound.closeGate = Completer<void>();
    await tester.pump(const Duration(milliseconds: 1));
    expect(countdown, findsNothing);
    expect(readyText, findsOneWidget);
    expect(sound.finalCount, 1);
    expect(sound.closeCount, 0);
    expect(recorder.startCount, 0);
    await tester.pump(_finalCueDuration);
    expect(readyText, findsOneWidget);
    expect(sound.closeCount, 0);
    expect(recorder.startCount, 0);
    expect(find.byKey(_transcript), findsNothing);
    finalGate.complete();
    await tester.pump();
    expect(sound.closeCount, 1);
    expect(recorder.startCount, 0);
    closeGate.complete();
    await tester.pump();
    await tester.pump();
    expect(readyText, findsNothing);
    expect(recorder.startCount, 1);
    expect(sound.closed, isTrue);

    final timer = find.text(formatDuration(_elapsed));
    final orb = find.byType(VoiceOrb);
    // Live text starts hidden; the «متن زنده» button reveals it.
    expect(find.byKey(_transcript), findsNothing);
    expect(find.byIcon(Icons.subtitles_off_rounded), findsOneWidget);
    // The status line is separate from the caption and stays visible.
    expect(_statusText(_listeningStatus), findsOneWidget);
    await tester.tap(find.byIcon(Icons.subtitles_off_rounded));
    await tester.pump();
    final transcriptBounds = tester.getRect(find.byKey(_transcript));
    final orbBounds = tester.getRect(orb);
    final person = find.text('صاحب سخن');
    // The live stage is full-bleed so the aurora reaches both screen edges.
    expect(tester.getTopLeft(find.byType(LiveVoiceStage)).dx, 0);
    expect(tester.getSize(find.byType(LiveVoiceStage)).width, 360);
    expect(
      orbBounds.top,
      greaterThan(tester.getBottomLeft(find.byType(SsAppBar)).dy),
    );
    // The elapsed time lives in the header, opposite the title.
    expect(
      find.descendant(of: find.byType(SsAppBar), matching: timer),
      findsOneWidget,
    );
    expect(
      find.descendant(
        of: find.byType(SsAppBar),
        matching: find.text('ضبط جلسه'),
      ),
      findsOneWidget,
    );
    expect(tester.widget<Text>(timer).style?.fontSize, 12.5);
    // The status line tucks under the lower edge of the orb box, and the
    // caption sits under the status line.
    final statusBounds = tester.getRect(_statusText(_listeningStatus));
    expect(statusBounds.top, greaterThan(orbBounds.center.dy));
    expect(statusBounds.top, lessThan(orbBounds.bottom));
    expect(statusBounds.bottom, lessThanOrEqualTo(transcriptBounds.top));
    expect(person, findsOneWidget);
    expect(find.text('سکوت'), findsOneWidget);
    expect(find.text('متن زنده'), findsOneWidget);
    expect(find.text('توقف موقت'), findsOneWidget);
    expect(find.text('پایان'), findsOneWidget);
    expect(tester.getRect(person).top, greaterThan(transcriptBounds.bottom));
    expect(find.byType(LiveTranscriptPanel), findsNothing);
    expect(tester.widget<VoiceOrb>(orb).active, isTrue);

    // The single mute button owns every input, not one microphone chip.
    expect(find.byIcon(Icons.mic_none_rounded), findsOneWidget);
    await tester.tap(find.byIcon(Icons.mic_none_rounded));
    await tester.pump();
    expect(recorder.mutedChannels.value, contains(0));
    expect(find.byIcon(Icons.mic_off_rounded), findsOneWidget);
    await tester.tap(find.byIcon(Icons.mic_off_rounded));
    await tester.pump();
    expect(recorder.mutedChannels.value, isEmpty);
    expect(find.byIcon(Icons.mic_none_rounded), findsOneWidget);

    // The live-text button only hides the caption; the recording keeps going.
    expect(find.byKey(_transcript), findsOneWidget);
    await tester.tap(find.byIcon(Icons.subtitles_rounded));
    await tester.pump();
    expect(find.byKey(_transcript), findsNothing);
    expect(find.byIcon(Icons.subtitles_off_rounded), findsOneWidget);
    expect(_statusText(_listeningStatus), findsOneWidget);
    await tester.tap(find.byIcon(Icons.subtitles_off_rounded));
    await tester.pump();
    expect(find.byKey(_transcript), findsOneWidget);
    expect(find.byIcon(Icons.subtitles_rounded), findsOneWidget);

    recorder.update(interrupted: true);
    await tester.pump();
    expect(tester.widget<VoiceOrb>(orb).active, isFalse);
    expect(find.byKey(_transcript), findsOneWidget);
    recorder.update();
    await tester.pump();
    expect(tester.widget<VoiceOrb>(orb).active, isTrue);

    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.hidden);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
    await tester.pump(const Duration(seconds: 2));
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.hidden);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pump();
    expect(tester.widget<VoiceOrb>(orb).active, isTrue);
    expect(recorder.startCount, 1);
    await tester.tap(timer);
    await tester.pump();
    expect(tester.widget<VoiceOrb>(orb).active, isFalse);
    await tester.tap(find.byIcon(Icons.play_arrow_rounded));
    await tester.pump();
    expect(tester.widget<VoiceOrb>(orb).active, isTrue);
    await tester.tap(find.byIcon(Icons.pause));
    await tester.pump();
    expect(tester.widget<VoiceOrb>(orb).active, isFalse);
    await tester.tap(find.byIcon(Icons.play_arrow));
    await tester.pump();
    expect(tester.widget<VoiceOrb>(orb).active, isTrue);
    expect(find.byType(SvgPicture), findsNothing);
    expect(tester.takeException(), isNull);

    // A long live note plus a short screen must not overflow the stage; the
    // orb and caption scale down together.
    tester.view.physicalSize = const Size(360, 480);
    recorder.live.value = const LiveTranscriptState(
      phase: LivePhase.lagging,
      lines: ['جلسه شروع شد'],
      note:
          'متن زنده کمی عقب است؛ ضبط بدون مشکل ادامه دارد و این توضیح '
          'برای بررسی ارتفاع صفحه در حالت کوتاه عمداً طولانی نوشته شده است.',
    );
    await tester.pump();
    expect(tester.takeException(), isNull);
  });

  testWidgets('reduced motion skips wind and keeps the countdown', (
    tester,
  ) async {
    final (recorder, sound) = await _openScreen(tester, reducedMotion: true);
    await tester.tap(find.byType(SsDiamondButton));
    await tester.pump();
    await tester.pump();

    expect(find.byType(SvgPicture), findsNothing);
    expect(
      find.descendant(
        of: find.byType(MeetingIllustration),
        matching: find.byType(CustomPaint),
      ),
      findsNothing,
    );
    expect(find.text('۳'), findsOneWidget);
    expect(sound.playCount, 1);
    expect(recorder.startCount, 0);
    expect(find.byKey(_transcript), findsNothing);
  });

  testWidgets('the header has no microphone menu or live toggle', (
    tester,
  ) async {
    await _openScreen(tester, reducedMotion: true);
    expect(find.byIcon(Icons.subtitles_outlined), findsNothing);
    expect(find.byTooltip('متن زنده روشن است'), findsNothing);
    expect(find.text('۰۰:۰۰'), findsNothing);
  });

  testWidgets('losing app focus cancels countdown before capture', (
    tester,
  ) async {
    final (recorder, sound) = await _openScreen(tester, reducedMotion: true);
    await tester.tap(find.byType(SsDiamondButton));
    await tester.pump();
    await tester.pump();
    expect(find.text('۳'), findsOneWidget);

    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
    await tester.pump(const Duration(seconds: 4));
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    expect(sound.closed, isTrue);
    expect(sound.playCount, 1);
    expect(recorder.startCount, 0);
    expect(find.byType(SsMicGlyph), findsOneWidget);
  });

  testWidgets('losing app focus during the final cue prevents capture', (
    tester,
  ) async {
    final (recorder, sound) = await _openScreen(tester, reducedMotion: true);
    final finalGate = sound.finalGate = Completer<void>();
    await tester.tap(find.byType(SsDiamondButton));
    await tester.pump();
    await tester.pump();
    await tester.pump(const Duration(seconds: 3));
    expect(find.text('آمادهٔ ضبط…'), findsOneWidget);
    expect(sound.finalCount, 1);
    expect(recorder.startCount, 0);

    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
    await tester.pump();
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    expect(sound.closed, isTrue);
    finalGate.complete();
    await tester.pump();
    expect(recorder.startCount, 0);
    expect(find.text('آمادهٔ ضبط…'), findsNothing);
    expect(find.byType(SsMicGlyph), findsOneWidget);
  });

  test(
    'countdown audio failure reports a code and releases the player',
    () async {
      final messenger =
          TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
      const channel = MethodChannel('com.ryanheise.just_audio.methods');
      messenger.setMockMethodCallHandler(channel, (call) async {
        if (call.method == 'init') throw PlatformException(code: 'unavailable');
        return <String, dynamic>{};
      });
      addTearDown(() => messenger.setMockMethodCallHandler(channel, null));

      final messages = <String?>[];
      final previousDebugPrint = debugPrint;
      debugPrint = (message, {wrapWidth}) => messages.add(message);
      addTearDown(() => debugPrint = previousDebugPrint);

      final sound = RecordingStartSound();
      await sound.play();
      await sound.playFinal();
      await sound.close();
      expect(
        messages.where(
          (message) => message?.startsWith('JN-REC-0002') ?? false,
        ),
        hasLength(1),
      );
    },
  );
}

final _people = [
  for (final (id, name) in [('p1', 'علی رضایی'), ('p2', 'سارا احمدی')])
    Person(
      clientId: id,
      name: name,
      visibility: PersonVisibility.private,
      version: 1,
      changeSeq: 1,
      mine: true,
      updatedAt: DateTime(2026, 1, 1),
    ),
];

Future<(_Recorder, _StartSound)> _openScreen(
  WidgetTester tester, {
  bool reducedMotion = false,
}) async {
  final recorder = _Recorder();
  final sound = _StartSound();
  tester.view.physicalSize = const Size(360, 640);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.resetPhysicalSize);
  addTearDown(tester.view.resetDevicePixelRatio);

  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        recorderControllerProvider.overrideWith(() => recorder),
        recordingStartSoundProvider.overrideWithValue(() => sound),
        peopleProvider.overrideWith((_) async => _people),
      ],
      child: MaterialApp(
        theme: buildAppTheme(),
        builder: (context, child) => MediaQuery(
          data: MediaQuery.of(
            context,
          ).copyWith(disableAnimations: reducedMotion),
          child: Directionality(
            textDirection: TextDirection.rtl,
            child: child!,
          ),
        ),
        home: const RecordingScreen(
          liveTranscript: SizedBox.expand(key: _transcript),
        ),
      ),
    ),
  );
  await tester.pump();
  return (recorder, sound);
}

class _Recorder extends RecorderController {
  int startCount = 0;
  List<Attendee> lastAttendees = const [];
  String lastOutputTypeCode = kBuiltinOutputType;

  void update({bool interrupted = false}) {
    channelWaveforms.value = [waveform];
    live.value = const LiveTranscriptState(phase: LivePhase.listening);
    state = RecorderState(
      status: RecorderStatus.recording,
      elapsed: _elapsed,
      interrupted: interrupted,
    );
  }

  @override
  Future<void> start({
    List<Attendee> attendees = const [],
    String outputTypeCode = kBuiltinOutputType,
    Map<String, String> outputTypeInputValues = const {},
  }) async {
    startCount++;
    lastAttendees = attendees;
    lastOutputTypeCode = outputTypeCode;
    update();
  }

  @override
  Future<void> pause() async =>
      state = state.copyWith(status: RecorderStatus.paused);

  @override
  Future<void> resume() async => update();

  @override
  Future<void> stop({String? streamError}) async {
    state = const RecorderState(
      savedMeetingId: 'test-meeting',
      error: 'جلسه ذخیره شد. پخش صدا را در جزئیات بررسی کنید. (JN-REC-0004)',
    );
  }
}

class _StartSound implements RecordingStartSound {
  int playCount = 0;
  int finalCount = 0;
  int closeCount = 0;
  bool closed = false;
  Completer<void>? finalGate;
  Completer<void>? closeGate;

  @override
  Future<void> play() async => playCount++;

  @override
  Future<void> playFinal() async {
    finalCount++;
    await finalGate?.future;
  }

  @override
  Future<void> close() async {
    closeCount++;
    await closeGate?.future;
    closed = true;
  }
}

class _DoNotAskToSend extends AskSendAfterRecording {
  @override
  Future<bool> build() async => false;
}

class _KeepRecordingLocal extends SendTranscriptEnabled {
  @override
  Future<bool> build() async => false;
}
