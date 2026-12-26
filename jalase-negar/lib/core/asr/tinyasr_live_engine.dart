import 'dart:async';
import 'dart:collection';
import 'dart:convert';
import 'dart:ffi';
import 'dart:io';
import 'dart:isolate';
import 'dart:typed_data';

import 'package:crypto/crypto.dart';
import 'package:ffi/ffi.dart';

import '../audio/wav.dart';
import '../models/model_catalog.dart';
import '../models/model_spec.dart';
import '../speaker/live_speakers.dart';
import '../models/model_store.dart';
import '../speaker/speaker_matcher.dart';
import 'timed_speaker_window.dart';
import 'inline_sound_events.dart';
import 'live_asr_engine.dart';

const tinyAsrLiveLab = bool.fromEnvironment('TINYASR_LIVE_LAB');
const tinyAsrLiveModelId = 'tinyasr-en-fa-lab-v1';

LiveAsrEngine? buildTinyAsrLiveLab(int threads) {
  const library = String.fromEnvironment('TINYASR_LAB_LIBRARY');
  const asr = String.fromEnvironment('TINYASR_LAB_ASR');
  const vad = String.fromEnvironment('TINYASR_LAB_VAD');
  if (!Platform.isMacOS || library.isEmpty || asr.isEmpty || vad.isEmpty) {
    return null;
  }
  return TinyAsrLiveEngine(
    library: library,
    asr: asr,
    vad: vad,
    threads: threads,
  );
}

final String? _bundledLibrary = _findBundledLibrary();

String? _findBundledLibrary() {
  final executable = File(Platform.resolvedExecutable);
  final String candidate;
  if (Platform.isMacOS) {
    candidate = executable.parent.parent.uri
        .resolve('Frameworks/libtinyasr.dylib')
        .toFilePath();
  } else if (Platform.isIOS) {
    candidate = executable.parent.uri
        .resolve('Frameworks/TinyASR.framework/TinyASR')
        .toFilePath();
  } else if (Platform.isWindows) {
    candidate = executable.parent.uri.resolve('tinyasr.dll').toFilePath();
  } else if (Platform.isAndroid) {
    candidate = 'libtinyasr.so';
  } else {
    return null;
  }
  try {
    final lib = DynamicLibrary.open(candidate);
    return lib.lookupFunction<Uint32 Function(), int Function()>(
              'tinyasr_version',
            )() ==
            7
        ? candidate
        : null;
  } on ArgumentError {
    return null;
  }
}

bool get hasBundledTinyAsr => _bundledLibrary != null;

TinyAsrLiveEngine? buildInstalledTinyAsr(
  ModelStore store,
  int threads, {
  LiveSpeakerConfig? speakers,
  ModelSpec? pack,
  String? language,
}) {
  final library = _bundledLibrary;
  if (library == null) return null;
  final spec = pack ?? ModelCatalog.tinyAsrEnFa;
  return TinyAsrLiveEngine(
    library: library,
    asr: store.filePath(spec, spec.files[0]),
    vad: store.filePath(spec, spec.files[1]),
    threads: threads,
    speakers: speakers,
    packId: spec.id,
    language: spec.resolveLanguage(language)!,
  );
}

Future<bool> canLoadInstalledTinyAsr(
  ModelStore store, {
  ModelSpec? pack,
  String? language,
}) async {
  final engine = buildInstalledTinyAsr(
    store,
    1,
    pack: pack,
    language: language,
  );
  if (engine == null) return false;
  try {
    final event = engine.events.firstWhere(
      (event) => event is LiveReady || event is LiveFailure,
    );
    await engine.start();
    return await event.timeout(const Duration(seconds: 20)) is LiveReady;
  } catch (_) {
    return false;
  } finally {
    await engine.dispose();
  }
}

Future<List<LiveUtterance>> recoverTinyAsrWav(
  ModelStore store,
  String path,
  int threads, {
  ModelSpec? pack,
  String? language,
}) async {
  final info = await readWavInfo(path);
  final file = File(path);
  // Do not infer speakers or silently mix independently recorded channels.
  if (info.channels != 1 ||
      info.sampleRate < 8000 ||
      info.sampleRate > 48000 ||
      info.dataBytes <= 0 ||
      info.dataBytes.isOdd ||
      info.dataOffset + info.dataBytes > await file.length()) {
    throw const FormatException('Unsupported recovery WAV');
  }
  final engine = buildInstalledTinyAsr(
    store,
    threads,
    pack: pack,
    language: language,
  );
  if (engine == null) throw StateError('Offline transcription is unavailable');
  final utterances = <LiveUtterance>[];
  var completed = false;
  var failed = false;
  final events = engine.events.listen((event) {
    if (event is LiveUtterance) utterances.add(event);
    if (event is LiveDone) completed = true;
    if (event is LiveFailure) failed = true;
  });
  try {
    await engine.start();
    await for (final chunk in readChannelSamples(
      path,
      info: info,
      channel: 0,
      targetSampleRate: 16000,
      chunkFrames: info.sampleRate,
    )) {
      final pcm = ByteData(chunk.samples.length * 2);
      for (var i = 0; i < chunk.samples.length; i++) {
        pcm.setInt16(
          i * 2,
          (chunk.samples[i] * 32768).round().clamp(-32768, 32767),
          Endian.little,
        );
      }
      await engine.feedFileChunk(pcm.buffer.asUint8List());
    }
    await engine.stop();
    if (!completed || failed) {
      throw StateError('Offline transcription recovery failed');
    }
    return utterances;
  } finally {
    await engine.dispose();
    await events.cancel();
  }
}

class TinyAsrLiveEngine implements LiveAsrEngine, SpeakerReconcilingEngine {
  TinyAsrLiveEngine({
    required this.library,
    required this.asr,
    required this.vad,
    required this.threads,
    this.speakers,
    this.packId = 'tinyasr-en-fa-v1',
    this.language = 'fa',
  });

  final String library, asr, vad;
  final int threads;
  final LiveSpeakerConfig? speakers;
  @override
  Map<String, SpeakerIdentity> reconciledSpeakers = const {};

  /// Catalog id of the language pack [asr] belongs to; the isolate re-reads
  /// its size and hash pins from [ModelCatalog].
  final String packId;

  /// Comma-separated language codes the session may recognize. Empty lets the
  /// model use all of its languages (slower: one full pass per language).
  final String language;
  final _events = StreamController<LiveEvent>();
  final _port = ReceivePort();
  final _done = Completer<void>();
  Completer<void>? _fileChunk;
  final _pending = Queue<Object>();
  SendPort? _send;
  bool _busy = false;
  int _queuedBytes = 0;
  bool _started = false, _stopping = false;
  Future<void>? _closing;

  @override
  Stream<LiveEvent> get events => _events.stream;

  @override
  Future<void> start() async {
    if (_started || _closing != null) return;
    _started = true;
    _port.listen((message) {
      if (_closing != null) {
        if (message is SendPort) message.send('abort');
        if (message == null) _port.close();
        return;
      }
      switch (message) {
        case SendPort port:
          _send = port;
          _pump();
        case int bytes:
          _queuedBytes -= bytes;
          _busy = false;
          _fileChunk?.complete();
          _fileChunk = null;
          _pump();
        case Map<String, SpeakerIdentity> names:
          reconciledSpeakers = names;
        case LiveDone event:
          _events.add(event);
          if (!_done.isCompleted) _done.complete();
        case LiveEvent event:
          _events.add(event);
        case null:
          _port.close();
          if (!_done.isCompleted) _fail();
        default:
          if (!_done.isCompleted) _fail();
      }
    });
    try {
      await Isolate.spawn(
        _run,
        (
          _port.sendPort,
          library,
          asr,
          vad,
          threads,
          packId,
          language,
          speakers,
        ),
        onError: _port.sendPort,
        onExit: _port.sendPort,
      );
    } catch (_) {
      _port.close();
      _fail();
    }
  }

  void _command(Object command) {
    _pending.add(command);
    _pump();
  }

  void _pump() {
    final port = _send;
    if (port == null || _busy || _pending.isEmpty) return;
    _busy = true;
    port.send(_pending.removeFirst());
  }

  @override
  void feed(Uint8List pcm16) {
    if (_stopping || _closing != null || pcm16.isEmpty) return;
    // ponytail: stop live text on overload; recover gaps from WAV when batch recovery lands.
    if (pcm16.length.isOdd || _queuedBytes + pcm16.length > 32000 * 10) {
      _fail();
      return;
    }
    _queuedBytes += pcm16.length;
    _command(TransferableTypedData.fromList([pcm16]));
  }

  Future<void> feedFileChunk(Uint8List pcm16) async {
    if (!_started || _stopping || _closing != null || _fileChunk != null) {
      throw StateError('Offline transcription file session is unavailable');
    }
    if (pcm16.isEmpty) return;
    final ack = _fileChunk = Completer<void>();
    feed(pcm16);
    await ack.future.timeout(const Duration(seconds: 45));
    if (_closing != null) {
      throw StateError('Offline transcription file session closed');
    }
  }

  @override
  void flush() {
    if (_stopping || _closing != null) return;
    if (_pending.isNotEmpty && _pending.last == 'flush') return;
    _command('flush');
  }

  @override
  Future<void> stop({Duration timeout = const Duration(seconds: 45)}) async {
    if (!_stopping && _closing == null && _started) {
      _stopping = true;
      _command('stop');
    }
    if (_started && _closing == null) {
      try {
        await _done.future.timeout(timeout);
      } on TimeoutException {
        _fail();
      }
    }
    await dispose();
  }

  void _fail() {
    if (_closing != null) return;
    _events.add(const LiveFailure(tinyAsrLiveFailure, fatal: true));
    unawaited(dispose());
  }

  @override
  Future<void> dispose() {
    if (_closing case final closing?) {
      return _events.hasListener ? closing : Future<void>.value();
    }
    _send?.send('abort');
    if (!_started) _port.close();
    _pending.clear();
    _fileChunk?.complete();
    _fileChunk = null;
    if (!_done.isCompleted) _done.complete();
    final closing = _events.close();
    _closing = closing;
    // A single-subscription stream can remain unlistened during setup teardown.
    return _events.hasListener ? closing : Future<void>.value();
  }
}

Future<Uint8List> _readModel(String path, int size, String digest) async {
  final file = await File(path).open();
  try {
    if (await file.length() != size) throw const FormatException('Model size');
    final bytes = await file.read(size);
    if (sha256.convert(bytes).toString() != digest) {
      throw const FormatException('Model hash');
    }
    return bytes;
  } finally {
    await file.close();
  }
}

Future<void> _run(
  (SendPort, String, String, String, int, String, String, LiveSpeakerConfig?)
  args,
) async {
  final (
    output,
    library,
    asrPath,
    vadPath,
    threads,
    packId,
    language,
    speakers,
  ) = args;
  final spec = ModelCatalog.byId(packId);
  final asrPin = spec.files[0].gzipPayload!;
  final vadPin = spec.files[1].gzipPayload!;
  final asr = await _readModel(asrPath, asrPin.sizeBytes, asrPin.sha256);
  final vad = await _readModel(vadPath, vadPin.sizeBytes, vadPin.sha256);
  final lib = DynamicLibrary.open(library);
  if (lib.lookupFunction<Uint32 Function(), int Function()>(
        'tinyasr_version',
      )() !=
      7) {
    throw const FormatException('Offline transcription ABI');
  }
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
  final setThreads = lib
      .lookupFunction<
        Void Function(Pointer<Void>, Uint32),
        void Function(Pointer<Void>, int)
      >('tinyasr_set_threads');
  final create = lib
      .lookupFunction<
        Pointer<Void> Function(
          Pointer<Void>,
          Pointer<Utf8>,
          Pointer<Utf8>,
          Pointer<NativeFunction<Double Function()>>,
          Uint32,
          Int32,
        ),
        Pointer<Void> Function(
          Pointer<Void>,
          Pointer<Utf8>,
          Pointer<Utf8>,
          Pointer<NativeFunction<Double Function()>>,
          int,
          int,
        )
      >('tinyasr_session_new');
  final push = lib
      .lookupFunction<
        Pointer<Utf8> Function(Pointer<Void>, Pointer<Float>, Size),
        Pointer<Utf8> Function(Pointer<Void>, Pointer<Float>, int)
      >('tinyasr_session_push');
  final finish = lib
      .lookupFunction<
        Pointer<Utf8> Function(Pointer<Void>),
        Pointer<Utf8> Function(Pointer<Void>)
      >('tinyasr_session_finish');
  final freeSession = lib
      .lookupFunction<
        Void Function(Pointer<Void>),
        void Function(Pointer<Void>)
      >('tinyasr_session_free');
  final model = using((arena) {
    final a = arena<Uint8>(asr.length)..asTypedList(asr.length).setAll(0, asr);
    final v = arena<Uint8>(vad.length)..asTypedList(vad.length).setAll(0, vad);
    return load(a, asr.length, v, vad.length, nullptr, 0);
  });
  if (model == nullptr) {
    throw const FormatException('Offline transcription load');
  }
  final commands = ReceivePort();
  Pointer<Void> session = nullptr;
  var samples = 0;
  var base = 0;
  final models = speakers?.open();
  final window = models == null ? null : TimedSpeakerWindow(models.labeler);
  try {
    // An unknown code silently enables all decoders, including unrelated languages.
    final count = lib
        .lookupFunction<
          Uint32 Function(Pointer<Void>),
          int Function(Pointer<Void>)
        >('tinyasr_lang_count');
    final codeAt = lib
        .lookupFunction<
          Pointer<Utf8> Function(Pointer<Void>, Uint32),
          Pointer<Utf8> Function(Pointer<Void>, int)
        >('tinyasr_lang');
    final available = {
      for (var i = 0, n = count(model); i < n; i++)
        codeAt(model, i).toDartString(),
    };
    if (language.isNotEmpty && !available.containsAll(language.split(','))) {
      throw const FormatException('Unsupported offline transcription language');
    }
    setThreads(model, threads.clamp(1, 4));
    output.send(commands.sendPort);
    output.send(const LiveReady());
    if (speakers != null && models == null) {
      output.send(const LiveSpeakersUnavailable());
    }
    await for (final command in commands) {
      if (command is TransferableTypedData) {
        final data = command.materialize().asByteData();
        if (session == nullptr) {
          session = using(
            (arena) => create(
              model,
              language.isEmpty
                  ? nullptr
                  : language.toNativeUtf8(allocator: arena),
              nullptr,
              nullptr,
              0,
              1,
            ),
          );
          if (session == nullptr) {
            throw const FormatException('Offline transcription session');
          }
        }
        final count = data.lengthInBytes ~/ 2;
        samples += count;
        using((arena) {
          final pcm = arena<Float>(count);
          final values = pcm.asTypedList(count);
          for (var i = 0; i < count; i++) {
            values[i] = data.getInt16(i * 2, Endian.little) / 32768;
          }
          window?.append(values);
          _publish(output, push(session, pcm, count), base, samples, window);
        });
        output.send(data.lengthInBytes);
      } else {
        if (command == 'abort') return;
        if (session != nullptr) {
          _publish(output, finish(session), base, samples, window);
          freeSession(session);
          session = nullptr;
          base = samples;
        }
        output.send(const LivePreview(''));
        if (command == 'stop') break;
        output.send(0);
      }
    }
    if (models != null) output.send(models.labeler.reconcile());
  } finally {
    models?.free();
    commands.close();
    if (session != nullptr) freeSession(session);
    free(model);
  }
  output.send(const LiveDone());
}

void _publish(
  SendPort port,
  Pointer<Utf8> json,
  int base,
  int samples,
  TimedSpeakerWindow? window,
) {
  if (json == nullptr) {
    throw const FormatException('Offline transcription output');
  }
  // The next native call invalidates this string.
  final events = (jsonDecode(json.toDartString()) as List)
      .cast<Map<String, dynamic>>();
  for (final event in events) {
    final type = event['type'];
    if (type != 'commit' && type != 'partial') continue;
    final words = <TimedWord>[];
    final joined = <bool>[];
    final text = StringBuffer();
    int? end;
    final raw = type == 'commit'
        ? event['words'] as List
        : [...event['open'] as List, ...event['tail'] as List];
    for (final word in raw.cast<Map<String, dynamic>>()) {
      final token = word['text'] as String;
      if (token.isEmpty) continue;
      if (text.isNotEmpty && word['join'] != true) text.write(' ');
      text.write(token);
      if (type == 'partial') continue;
      final a = (word['start'] as num).toDouble();
      final b = (word['end'] as num).toDouble();
      if (!a.isFinite ||
          !b.isFinite ||
          a < 0 ||
          b < a ||
          b > (samples - base) / 16000 + 0.005) {
        throw const FormatException('Offline transcription word time');
      }
      final start = (base / 16 + a * 1000).round().clamp(0, samples ~/ 16);
      end = (base / 16 + b * 1000).round().clamp(start, samples ~/ 16);
      words.add(TimedWord(token, start));
      joined.add(word['join'] == true);
    }
    if (type == 'partial') {
      port.send(LivePreview(text.toString()));
    } else if (words.isNotEmpty) {
      port.send(const LivePreview(''));
      if (window != null) {
        try {
          final turns = window.split(words, joined, end!);
          if (turns.isNotEmpty) {
            for (final turn in turns) {
              port.send(turn);
            }
            continue;
          }
        } catch (_) {
          // A speaker model failure must not discard committed text.
        }
        port.send(const LiveSpeakersUnavailable());
      }
      port.send(
        LiveUtterance(
          startMs: words.first.startMs,
          endMs: end!,
          text: text.toString(),
          words: words,
          nativeTimestamps: true,
        ),
      );
    }
  }
}
