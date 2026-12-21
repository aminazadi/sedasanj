import 'dart:async';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/asr/inline_sound_events.dart';
import 'package:jalase_negar/core/asr/timed_speaker_window.dart';
import 'package:jalase_negar/core/platform/processing_service.dart';
import 'package:jalase_negar/core/platform/recording_notice.dart';
import 'package:jalase_negar/core/speaker/speaker_labeler.dart';
import 'package:jalase_negar/core/speaker/speaker_matcher.dart';

class _Turns implements UtteranceLabeler {
  @override
  List<LabeledPart> label(Float32List speech, {required int startMs}) {
    expect(startMs, 500);
    expect(speech.length, 16000);
    expect(speech.first, 1);
    expect(speech.last, 2);
    return const [
      LabeledPart(
        startMs: 500,
        endMs: 1000,
        speakers: [SpeakerIdentity(name: 'الف')],
      ),
      LabeledPart(
        startMs: 1000,
        endMs: 1500,
        speakers: [
          SpeakerIdentity(name: 'ب'),
          SpeakerIdentity(name: 'ج'),
        ],
        overlap: true,
        confidence: 40,
      ),
    ];
  }
}

void main() {
  test('TinyASR maps joined tokens and overlap across the ring boundary', () {
    final window = TimedSpeakerWindow(_Turns(), seconds: 1)
      ..append(Float32List(16000)..fillRange(0, 16000, 1))
      ..append(Float32List(8000)..fillRange(0, 8000, 2));
    final turns = window.split(
      const [
        TimedWord('در', 500),
        TimedWord('ود', 700),
        TimedWord('سلام', 1100),
      ],
      [false, true, false],
      1500,
    );
    expect(turns.map((t) => t.text), ['درود', 'سلام']);
    expect(turns.first.speaker?.name, 'الف');
    expect(turns.first.endMs, 1100);
    expect(turns.last.nativeTimestamps, isTrue);
    expect(turns.last.speaker2?.name, 'ج');
    expect(turns.last.overlap, isTrue);
    expect(turns.last.speakerConfidence, 40);
    expect(window.split(const [TimedWord('قدیمی', 0)], [false], 400), isEmpty);
  });

  test('notice follows sample time and exposes only applicable actions', () {
    const elapsed = Duration(hours: 1, minutes: 3, seconds: 5);
    const running = RecordingNotice(elapsed);
    const paused = RecordingNotice(elapsed, paused: true);
    expect(running.title, contains('۱:۰۳:۰۵'));
    expect(running.buttons.single.id, 'pause');
    expect(paused.buttons.single.id, 'resume');
    expect(paused.title, contains('مکث'));
    expect(const RecordingNotice(elapsed, interrupted: true).buttons, isEmpty);
    expect(waveIcon.metaDataName, 'sedasanj.wave');
  });

  test('a processing stop cannot overtake a microphone start', () async {
    final gate = Completer<void>();
    final log = <int>[];
    final start = ForegroundSlot.run(() async {
      await gate.future;
      log.add(1);
    });
    final stop = ForegroundSlot.run(() async {
      log.add(2);
    });
    await Future<void>.delayed(Duration.zero);
    expect(log, isEmpty);
    gate.complete();
    await Future.wait([start, stop]);
    expect(log, [1, 2]);
  });
}
