import 'dart:convert';
import 'dart:ffi';
import 'dart:io';
import 'dart:typed_data';

import 'package:crypto/crypto.dart';
import 'package:ffi/ffi.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/audio/wav.dart';

void main() {
  final env = Platform.environment;
  test(
    'TinyASR ABI 7 decodes Persian PCM with native word times',
    () async {
      final lib = DynamicLibrary.open(env['TINYASR_LAB_LIBRARY']!);
      expect(
        lib.lookupFunction<Uint32 Function(), int Function()>(
          'tinyasr_version',
        )(),
        7,
      );
      final load = lib
          .lookupFunction<
            Pointer<Void> Function(
              Pointer<Uint8>,
              Size,
              Pointer<Uint8>,
              Size,
              Pointer<Utf8>,
              Size,
            ),
            Pointer<Void> Function(
              Pointer<Uint8>,
              int,
              Pointer<Uint8>,
              int,
              Pointer<Utf8>,
              int,
            )
          >('tinyasr_load');
      final free = lib
          .lookupFunction<
            Void Function(Pointer<Void>),
            void Function(Pointer<Void>)
          >('tinyasr_free');
      final threads = lib
          .lookupFunction<
            Void Function(Pointer<Void>, Uint32),
            void Function(Pointer<Void>, int)
          >('tinyasr_set_threads');
      final fileNew = lib
          .lookupFunction<
            Pointer<Void> Function(
              Pointer<Void>,
              Pointer<Float>,
              Size,
              Pointer<Utf8>,
              Uint32,
            ),
            Pointer<Void> Function(
              Pointer<Void>,
              Pointer<Float>,
              int,
              Pointer<Utf8>,
              int,
            )
          >('tinyasr_file_new');
      final next = lib
          .lookupFunction<
            Pointer<Utf8> Function(Pointer<Void>),
            Pointer<Utf8> Function(Pointer<Void>)
          >('tinyasr_file_next');
      final fileFree = lib
          .lookupFunction<
            Void Function(Pointer<Void>),
            void Function(Pointer<Void>)
          >('tinyasr_file_free');

      final asr = await _verified(
        env['TINYASR_LAB_ASR']!,
        34619127,
        '35464d05b0f542c898a1194fb7d5abcb99f2743760abcf4dc48934e08a0583c8',
      );
      final vad = await _verified(
        env['TINYASR_LAB_VAD']!,
        2204103,
        'f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31',
      );
      final wav = env['TINYASR_LAB_WAV']!;
      final info = await readWavInfo(wav);
      expect(info.channels, 1);
      expect(info.sampleRate, 16000);
      expect(info.dataBytes, inInclusiveRange(2, 60 * 16000 * 2));
      expect(info.dataBytes.isEven, isTrue);
      final audio = await File(wav).open();
      final Uint8List bytes;
      try {
        await audio.setPosition(info.dataOffset);
        bytes = await audio.read(info.dataBytes);
        expect(bytes.length, info.dataBytes);
      } finally {
        await audio.close();
      }

      // ponytail: short offline desktop fixture only; add bounded windows and
      // isolate ownership before connecting batch transcription to the app.
      using((arena) {
        final asrBuffer = arena<Uint8>(asr.length);
        asrBuffer.asTypedList(asr.length).setAll(0, asr);
        final vadBuffer = arena<Uint8>(vad.length);
        vadBuffer.asTypedList(vad.length).setAll(0, vad);
        final model = load(
          asrBuffer,
          asr.length,
          vadBuffer,
          vad.length,
          nullptr,
          0,
        );
        expect(model, isNot(nullptr));
        try {
          threads(model, 1);
          final pcmBuffer = arena<Float>(info.frameCount);
          final pcm = pcmBuffer.asTypedList(info.frameCount);
          final data = ByteData.sublistView(bytes);
          for (var i = 0; i < pcm.length; i++) {
            pcm[i] = data.getInt16(i * 2, Endian.little) / 32768;
          }
          final file = fileNew(
            model,
            pcmBuffer,
            pcm.length,
            'fa'.toNativeUtf8(allocator: arena),
            0,
          );
          expect(file, isNot(nullptr));
          try {
            var foundPersian = false;
            var foundTimedWord = false;
            final persian = RegExp(r'[ء-غف-يپچژکگی]');
            for (var ptr = next(file); ptr != nullptr; ptr = next(file)) {
              // Copy before next() invalidates the borrowed native JSON.
              final words = jsonDecode(ptr.toDartString()) as List<dynamic>;
              for (final word in words.cast<Map<String, dynamic>>()) {
                final start = word['start'] as num;
                final end = word['end'] as num;
                expect(start, inInclusiveRange(0, end));
                expect(end, inInclusiveRange(start, pcm.length / 16000));
                foundPersian |= persian.hasMatch(word['text'] as String);
                foundTimedWord |= end > start;
              }
            }
            expect(foundPersian, isTrue);
            expect(foundTimedWord, isTrue);
          } finally {
            fileFree(file);
          }
        } finally {
          free(model);
        }
      });
    },
    skip: env['TINYASR_LAB_LIBRARY'] == null
        ? 'Set TINYASR_LAB_* for the offline native smoke.'
        : false,
  );
}

Future<Uint8List> _verified(String path, int size, String digest) async {
  final file = File(path);
  expect(await file.length(), size);
  final bytes = await file.readAsBytes();
  expect(sha256.convert(bytes).toString(), digest);
  return bytes;
}
