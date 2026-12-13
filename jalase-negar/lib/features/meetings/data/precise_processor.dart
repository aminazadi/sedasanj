import 'dart:async';
import 'dart:isolate';
import 'dart:math' as math;
import 'dart:typed_data';

import 'package:sherpa_onnx/sherpa_onnx.dart' as sherpa;

import '../../../core/asr/asr_common.dart';
import '../../../core/audio/wav.dart';
import '../../../core/speaker/overlap_planner.dart';
import '../../../core/speaker/sherpa_speaker.dart';
import '../../../core/speaker/speaker_matcher.dart';
import '../../people/data/person.dart';
import 'precise_labels.dart';

/// Longest recording the on-device diarizer accepts. The whole waveform is
/// held in memory (twice, once more inside the native library), about 8 MB per
/// minute. Server-side diarization has no such cap: its turns are read from
/// disk in short spans, so a 3-hour meeting only keeps a few seconds of audio
/// in memory at a time. ⚠ the server path still needs lab confirmation on a
/// real long recording and phone.
const Duration kPreciseMaxDuration = Duration(minutes: 40);

/// Beyond this length an on-device pass after a failed server run is slower
/// than simply retrying the server, so the app reports the failure instead of
/// silently starting a multi-minute local analysis.
const Duration kLocalFallbackMaxDuration = Duration(minutes: 15);

/// Plain data for the isolate that runs the analysis.
class PreciseRequest {
  const PreciseRequest({
    required this.wavPath,
    required this.segmentationModelPath,
    required this.embeddingModelPath,
    required this.enrolled,
    this.progressPort,
    this.serverTurns,
    this.threads = 2,
  });

  final String wavPath;
  final String segmentationModelPath;
  final String embeddingModelPath;
  final List<Map<String, Object?>> enrolled;
  final SendPort? progressPort;
  final List<SpeakerTurn>? serverTurns;

  /// Cores this analysis may use (the owner's CPU limit in Settings).
  final int threads;
}

typedef PreciseRunner =
    Future<PreciseAnalysis> Function(PreciseRequest request);

/// The analysis was stopped because a new recording is starting. The meeting
/// stays "pending" and is analysed after the recording ends.
class PreciseCancelled implements Exception {
  const PreciseCancelled();

  @override
  String toString() => 'speaker analysis cancelled for a new recording';
}

class _PreciseFailure {
  const _PreciseFailure(this.message);
  final String message;
}

void _preciseEntry((PreciseRequest, SendPort) args) {
  final (request, port) = args;
  analyzePrecise(request).then(
    (analysis) => port.send(analysis),
    onError: (Object error) => port.send(
      _PreciseFailure(
        error is FormatException ? error.message : 'analysis_failed',
      ),
    ),
  );
}

/// Runs [analyzePrecise] in a separate isolate, so the screen stays smooth.
Future<PreciseAnalysis> runPreciseInIsolate(PreciseRequest request) async {
  final results = ReceivePort();
  final errors = ReceivePort();
  final exits = ReceivePort();
  final isolate = await Isolate.spawn(
    _preciseEntry,
    (request, results.sendPort),
    onError: errors.sendPort,
    onExit: exits.sendPort,
  );
  final done = Completer<PreciseAnalysis>();
  void succeed(PreciseAnalysis analysis) {
    if (!done.isCompleted) done.complete(analysis);
  }

  void fail(Object error) {
    if (!done.isCompleted) done.completeError(error);
  }

  final subscriptions = [
    results.listen((message) {
      if (message is _PreciseFailure) {
        fail(FormatException(message.message));
      } else {
        succeed(message as PreciseAnalysis);
      }
    }),
    errors.listen((message) => fail(StateError('$message'))),
    // The result travels on another port; give it a moment before treating
    // the exit as a cancellation.
    exits.listen(
      (_) => Future<void>.delayed(
        const Duration(milliseconds: 100),
        () => fail(const PreciseCancelled()),
      ),
    ),
  ];
  try {
    return await done.future;
  } finally {
    isolate.kill(priority: Isolate.immediate);
    for (final subscription in subscriptions) {
      await subscription.cancel();
    }
    results.close();
    errors.close();
    exits.close();
  }
}

/// Layer B: diarizes the whole recording (global clustering keeps labels
/// consistent for the entire meeting), then names each cluster by matching
/// its clean (non-overlapping) speech to the enrolled people.
Future<PreciseAnalysis> analyzePrecise(PreciseRequest request) async {
  sherpa.initBindings();
  final info = await readWavInfo(request.wavPath);
  final serverTurns = request.serverTurns;
  final useServer = serverTurns != null && serverTurns.isNotEmpty;
  // The 40-minute cap protects the on-device diarizer, which needs the whole
  // waveform in memory. With server turns we only read the spans we embed.
  if (!useServer && info.duration > kPreciseMaxDuration) {
    throw const FormatException('recording_too_long');
  }
  final audio = useServer ? null : await _loadAudio(request.wavPath, info);

  List<SpeakerTurn> turns;
  SherpaDiarizer? diarizer;
  final embedder = SherpaVoiceEmbedder.tryCreate(
    request.embeddingModelPath,
    numThreads: request.threads,
  );
  if (embedder == null) {
    embedder?.free();
    throw const FormatException('models_unavailable');
  }
  try {
    if (useServer) {
      turns = serverTurns;
    } else {
      diarizer = SherpaDiarizer.tryCreate(
        segmentationModelPath: request.segmentationModelPath,
        embeddingModelPath: request.embeddingModelPath,
        numThreads: request.threads,
      );
      if (diarizer == null) {
        throw const FormatException('models_unavailable');
      }
      turns = diarizer.diarizeWithProgress(audio!, (done, total) {
        if (total > 0) {
          request.progressPort?.send((done * 99 ~/ total).clamp(0, 99));
        }
      });
    }
    final matcher = SpeakerMatcher([
      for (final e in request.enrolled) EnrolledVoice.fromMap(e),
    ]);
    final identities = <int, SpeakerIdentity>{};
    final clusters = {for (final t in turns) t.speaker}.toList()..sort();
    // Name clusters in order of first appearance so "Unknown N" reads naturally.
    clusters.sort(
      (a, b) => turns
          .firstWhere((t) => t.speaker == a)
          .startMs
          .compareTo(turns.firstWhere((t) => t.speaker == b).startMs),
    );
    for (final cluster in clusters) {
      final Float32List sample;
      final bool enough;
      if (useServer) {
        final clean = cleanSpans(turns, cluster)
          ..sort((a, b) => (b.$2 - b.$1).compareTo(a.$2 - a.$1));
        final cleanMs = clean.fold<int>(
          0,
          (sum, span) => sum + (span.$2 - span.$1),
        );
        enough = cleanMs >= 1000; // 1 s
        final spans = enough
            ? clean
            : [
                for (final t in turns)
                  if (t.speaker == cluster) (t.startMs, t.endMs),
              ];
        sample = await _gatherFile(request.wavPath, info, spans);
      } else {
        final clean = _longestClean(audio!, turns, cluster);
        enough = clean.length >= kAsrSampleRate; // 1 s
        sample = enough ? clean : _all(audio, turns, cluster);
      }
      if (sample.length < kAsrSampleRate ~/ 2) continue;
      final embedding = embedder.embed(sample);
      if (embedding == null) continue;
      identities[cluster] = matcher.identify(embedding, reliable: enough);
    }
    request.progressPort?.send(99);
    return PreciseAnalysis(turns: turns, identities: identities);
  } finally {
    diarizer?.free();
    embedder.free();
  }
}

const int _maxClusterSamples = 20 * kAsrSampleRate;

Float32List _longestClean(
  Float32List audio,
  List<SpeakerTurn> turns,
  int cluster,
) {
  final spans = cleanSpans(turns, cluster)
    ..sort((a, b) => (b.$2 - b.$1).compareTo(a.$2 - a.$1));
  return _gather(audio, spans);
}

Float32List _all(Float32List audio, List<SpeakerTurn> turns, int cluster) =>
    _gather(audio, [
      for (final t in turns)
        if (t.speaker == cluster) (t.startMs, t.endMs),
    ]);

Float32List _gather(Float32List audio, List<(int, int)> spans) {
  final out = <Float32List>[];
  var n = 0;
  for (final (from, to) in spans) {
    if (n >= _maxClusterSamples) break;
    final a = (from * kAsrSampleRate ~/ 1000).clamp(0, audio.length);
    final b = math.min(
      (to * kAsrSampleRate ~/ 1000).clamp(0, audio.length),
      a + (_maxClusterSamples - n),
    );
    if (b <= a) continue;
    out.add(Float32List.sublistView(audio, a, b));
    n += b - a;
  }
  final joined = Float32List(n);
  var at = 0;
  for (final piece in out) {
    joined.setRange(at, at + piece.length, piece);
    at += piece.length;
  }
  return joined;
}

/// [gather] for a recording that is too long to hold in memory: reads only
/// the requested spans from the WAV, still capped at [_maxClusterSamples].
Future<Float32List> _gatherFile(
  String wavPath,
  WavInfo info,
  List<(int, int)> spans,
) async {
  final pieces = <Float32List>[];
  var total = 0;
  for (final (from, to) in spans) {
    if (total >= _maxClusterSamples) break;
    if (to <= from) continue;
    final roomMs = (_maxClusterSamples - total) * 1000 ~/ kAsrSampleRate;
    final end = math.min(to, from + roomMs);
    if (end <= from) break;
    final buffer = <Float32List>[];
    var length = 0;
    await for (final chunk in readChannelSamples(
      wavPath,
      info: info,
      channel: 0,
      targetSampleRate: kAsrSampleRate,
      fromMs: from,
      toMs: end,
    )) {
      buffer.add(chunk.samples);
      length += chunk.samples.length;
      if (total + length >= _maxClusterSamples) break;
    }
    if (length == 0) continue;
    final piece = Float32List(length);
    var at = 0;
    for (final part in buffer) {
      piece.setRange(at, at + part.length, part);
      at += part.length;
    }
    pieces.add(piece);
    total += length;
  }
  final joined = Float32List(total);
  var at = 0;
  for (final piece in pieces) {
    joined.setRange(at, at + piece.length, piece);
    at += piece.length;
  }
  return joined;
}

Future<Float32List> _loadAudio(String wavPath, WavInfo info) async {
  final pieces = <Float32List>[];
  var total = 0;
  await for (final chunk in readChannelSamples(
    wavPath,
    info: info,
    channel: 0,
    targetSampleRate: kAsrSampleRate,
  )) {
    pieces.add(chunk.samples);
    total += chunk.samples.length;
  }
  final audio = Float32List(total);
  var at = 0;
  for (final piece in pieces) {
    audio.setRange(at, at + piece.length, piece);
    at += piece.length;
  }
  return audio;
}

/// Plain data for the isolate that builds voiceprints from a meeting.
class VoiceprintRequest {
  const VoiceprintRequest({
    required this.wavPath,
    required this.embeddingModelPath,
    required this.groups,
    this.threads = 2,
  });

  final String wavPath;
  final String embeddingModelPath;

  /// Each group is a list of `[startMs, endMs]` pairs of one speaker; one
  /// embedding is made per group.
  final List<List<List<int>>> groups;

  /// Cores this extraction may use (the owner's CPU limit in Settings).
  final int threads;
}

/// An embedding made from one group of spans, and how long that speech was.
class ExtractedVoiceprint {
  const ExtractedVoiceprint({
    required this.embedding,
    required this.durationMs,
  });

  final Float32List embedding;
  final int durationMs;
}

typedef VoiceprintExtractor =
    Future<List<ExtractedVoiceprint>> Function(VoiceprintRequest request);

Future<List<ExtractedVoiceprint>> extractVoiceprintsInIsolate(
  VoiceprintRequest request,
) => Isolate.run(() => extractVoiceprints(request));

/// Embeds each group of a speaker's spans. Groups that are too short or that
/// the model rejects are skipped.
Future<List<ExtractedVoiceprint>> extractVoiceprints(
  VoiceprintRequest request,
) async {
  sherpa.initBindings();
  final info = await readWavInfo(request.wavPath);
  if (info.duration > kPreciseMaxDuration) {
    throw const FormatException('recording_too_long');
  }
  final audio = await _loadAudio(request.wavPath, info);
  final embedder = SherpaVoiceEmbedder.tryCreate(
    request.embeddingModelPath,
    numThreads: request.threads,
  );
  if (embedder == null) throw const FormatException('models_unavailable');
  try {
    final out = <ExtractedVoiceprint>[];
    for (final group in request.groups) {
      final sample = _gather(audio, [for (final g in group) (g[0], g[1])]);
      if (sample.length < 2 * kAsrSampleRate) continue;
      final embedding = embedder.embed(sample);
      if (embedding == null) continue;
      out.add(
        ExtractedVoiceprint(
          embedding: embedding,
          durationMs: sample.length * 1000 ~/ kAsrSampleRate,
        ),
      );
    }
    return out;
  } finally {
    embedder.free();
  }
}
