import 'dart:async';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/asr/live_asr_engine.dart';
import 'package:jalase_negar/core/asr/tinyasr_live_engine.dart';
import 'package:jalase_negar/core/audio/wav.dart';

void main() {
  test('a full queue fails without accepting more PCM', () async {
    final engine = TinyAsrLiveEngine(library: '', asr: '', vad: '', threads: 1);
    final events = engine.events.toList();
    engine.feed(Uint8List(320002));
    engine.feed(Uint8List(2));
    expect(
      (await events).whereType<LiveFailure>().single.message,
      contains('JN-ASR-0003'),
    );
    await engine.dispose();
  });

  final env = Platform.environment;
  test(
    'TinyASR streams Persian and preserves time across a pause',
    () async {
      final path = env['TINYASR_LAB_WAV']!;
      final info = await readWavInfo(path);
      expect(info.channels, 1);
      expect(info.sampleRate, 16000);
      expect(info.dataBytes, inInclusiveRange(2, 60 * 32000));
      expect(info.dataBytes.isEven, isTrue);
      final wav = await File(path).open();
      final Uint8List pcm;
      try {
        await wav.setPosition(info.dataOffset);
        pcm = await wav.read(info.dataBytes);
        expect(pcm.length, info.dataBytes);
      } finally {
        await wav.close();
      }

      final engine = TinyAsrLiveEngine(
        library: env['TINYASR_LAB_LIBRARY']!,
        asr: env['TINYASR_LAB_ASR']!,
        vad: env['TINYASR_LAB_VAD']!,
        threads: 1,
      );
      addTearDown(engine.dispose);
      final events = <LiveEvent>[];
      final ready = Completer<void>();
      final paused = Completer<void>();
      final subscription = engine.events.listen((event) {
        events.add(event);
        if (event is LiveReady) ready.complete();
        if (event is LivePreview &&
            event.text.isEmpty &&
            events.whereType<LiveUtterance>().isNotEmpty &&
            !paused.isCompleted) {
          paused.complete();
        }
      });
      addTearDown(subscription.cancel);
      await engine.start();
      await ready.future.timeout(const Duration(seconds: 10));
      for (var pass = 0; pass < 2; pass++) {
        for (var i = 0; i < pcm.length; i += 6400) {
          engine.feed(
            Uint8List.sublistView(pcm, i, (i + 6400).clamp(0, pcm.length)),
          );
          await Future<void>.delayed(const Duration(milliseconds: 25));
        }
        if (pass == 0) {
          engine.flush();
          await paused.future.timeout(const Duration(seconds: 10));
        }
      }
      await engine.stop(timeout: const Duration(seconds: 10));
      expect(events.whereType<LiveFailure>(), isEmpty);
      expect(events.whereType<LiveDone>(), hasLength(1));
      expect(
        events.whereType<LivePreview>().any((event) => event.text.isNotEmpty),
        isTrue,
      );
      final commits = events.whereType<LiveUtterance>().toList();
      final clipMs = pcm.length ~/ 32;
      expect(commits.any((line) => line.endMs <= clipMs), isTrue);
      expect(commits.any((line) => line.startMs >= clipMs), isTrue);
      for (final line in commits) {
        expect(line.nativeTimestamps, isTrue);
        expect(line.endMs, inInclusiveRange(line.startMs, 2 * clipMs + 1));
      }
      expect(
        commits.map((line) => line.text).join(' '),
        matches(RegExp(r'[ء-غف-يپچژکگی]')),
      );
    },
    skip: env['TINYASR_LAB_LIBRARY'] == null
        ? 'Set TINYASR_LAB_* for the offline native smoke.'
        : false,
  );
}
