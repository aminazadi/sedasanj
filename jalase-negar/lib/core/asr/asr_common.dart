import 'dart:math' as math;
import 'dart:typed_data';

import '../text/persian_lexicon.dart';

/// ASR helpers shared by the post-recording transcriber and the live engine.

const int kAsrSampleRate = 16000;
const double kAsrWindowSeconds = 30.0;
const double kTargetSpeechRms = 0.08;
const double kMaxQuietGain = 8.0;
const int kAsrPreRollSamples = (kAsrSampleRate * 3) ~/ 4;
const int kAsrPostRollSamples = (kAsrSampleRate * 3) ~/ 4;
const int kAsrHistorySamples = kAsrSampleRate * 3;
const int kAsrDuplicateWindowMs = 1200;
const int kAsrDuplicateMinChars = 8;
const double kAsrDuplicateTokenRatio = 0.85;
const int kAsrRecentKeep = 8;

/// Segmentation name of the draft written while recording: Silero VAD fed
/// live, gain applied per utterance, no coverage pass and no denoiser.
const String kLiveSegmentation = 'silero-vad-live';

/// Directional marks, byte-order marks and other invisible formatting
/// characters that native engines and keyboards leak into the text.
final _invisibleCharacters = RegExp(
  r'[\u200B\u200E\u200F\u202A-\u202E\u2066-\u2069\uFEFF]',
);

/// Control characters that never belong in a transcript (newlines and tabs
/// are handled separately).
final _controlCharacters = RegExp(r'[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]');

/// Applies conservative, meaning-preserving cleanup to raw Persian ASR text.
///
/// ASR vocabularies can emit Arabic Yeh/Kaf, combining marks, invisible
/// formatting characters and stray spaces even when the rest of the app uses
/// Persian Unicode. Keeping this normalization here makes duplicate detection,
/// live rendering, search and later LLM correction agree on the same text
/// without inventing punctuation or words.
String normalizePersianAsrText(String input) {
  var text = input
      .replaceAll('\r\n', '\n')
      .replaceAll('\r', '\n')
      .replaceAll('ي', 'ی')
      .replaceAll('ى', 'ی')
      .replaceAll('ك', 'ک')
      .replaceAll('ۀ', 'هٔ')
      .replaceAll('\u0640', '')
      .replaceAll(RegExp(r'[\u064B-\u065F\u0670]'), '')
      .replaceAll(_invisibleCharacters, '')
      .replaceAll(_controlCharacters, '')
      .replaceAll('\u00A0', ' ')
      .replaceAll('\u200D', '');
  // A zero-width non-joiner is meaningful only between two letters.
  text = text
      .replaceAll(RegExp(r'\u200C+'), '\u200C')
      .replaceAll(RegExp(r'\u200C(?=\s|$)'), '')
      .replaceAllMapped(RegExp(r'(^|\s)\u200C'), (match) => match[1]!)
      .replaceAll(RegExp(r'[ \t]+'), ' ');
  // Punctuation cleanup: one mark, no space before it, one space after it
  // when a Persian letter follows (digits keep decimals intact).
  const marks = r'،؛,.!?؟:…';
  text = text
      .replaceAll(RegExp(r'\.{3,}'), '…')
      .replaceAllMapped(RegExp(r'([!؟?])\1+'), (match) => match[1]!)
      .replaceAll(RegExp(r'،{2,}'), '،')
      .replaceAllMapped(RegExp(' +([$marks])'), (match) => match[1]!)
      .replaceAllMapped(
        RegExp('([$marks])(?![0-9۰-۹٠-٩])(?=[\\u0600-\\u06FF])'),
        (match) => '${match[1]} ',
      )
      .replaceAllMapped(RegExp(r'([«(\[]) +'), (match) => match[1]!)
      .replaceAllMapped(RegExp(r' +([»)\]])'), (match) => match[1]!)
      .replaceAll(RegExp(r' *\n *'), '\n')
      .replaceAll(RegExp(r'\n{3,}'), '\n\n')
      .trim();
  return text;
}

/// Stems of the Persian verb forms that follow the prefixes «می»/«نمی».
///
/// Only these are joined, so «می» as a standalone word (wine, a name) keeps
/// its space: the list is deliberately about forms that occur in speech.
const _verbStems = [
  'آ', 'آمد', 'آی', 'ارز', 'افت', 'اندیش', 'ایست', 'بایست', 'بر', 'بین',
  'پرس', 'پوش', 'چرخ', 'توان', 'خوان', 'خوا', 'خور', 'دار', 'دان', 'ده', 'دید',
  'رفت', 'رس', 'رو', 'زن', 'ساز', 'سنج', 'شو', 'شنو', 'فهم', 'کش', 'کن',
  'گو', 'لرز', 'مان', 'نویس', 'یاب',
];

/// The Telegram-style layer on top of [normalizePersianAsrText]: joins the
/// prefixes and suffixes that Persian writes with a zero-width non-joiner.
///
/// It never changes a word itself, only the space (or lack of one) between a
/// word and its prefix/suffix, so names and technical terms stay intact. With
/// [lexicon] every join is checked against the dictionary first and a word
/// whose only known spelling uses a different non-joiner is repaired.
String autoCorrectPersianText(String input, {PersianLexicon? lexicon}) {
  var text = normalizePersianAsrText(input);
  // «می»/«نمی» is a prefix, not a word, before a verb: می‌شود، نمی‌توانیم.
  text = text.replaceAllMapped(
    RegExp('(^|[\\s،؛.!?؟:«»()\\[\\]\'"])(ن?می) ([\\u0600-\\u06FF]+)'),
    (match) {
      final prefix = match[2]!;
      final next = match[3]!;
      if (lexicon == null) {
        final isVerb = _verbStems.any(
          (stem) => next.startsWith(stem) && next.length > stem.length,
        );
        return isVerb ? '${match[1]}$prefix\u200C$next' : match[0]!;
      }
      if (lexicon.isKnown('$prefix\u200C$next')) {
        return '${match[1]}$prefix\u200C$next';
      }
      if (lexicon.isKnown('$prefix$next')) {
        return '${match[1]}$prefix$next';
      }
      return match[0]!;
    },
  );
  // The plural suffix attaches to its noun: کتاب‌ها، آن‌های من.
  text = text.replaceAllMapped(
    RegExp(
      r'([\u0600-\u06FF]{2,}) +ها'
      r'(?=(ی|یی|یم|یت|یش|یمان|یتان|یشان|ست|م|ت|ش)?([\s،؛.!?؟:]|$))',
    ),
    (match) {
      final attached = '${match[1]}\u200Cها${match[2] ?? ''}';
      if (lexicon == null || lexicon.isKnown(attached)) {
        return '${match[1]}\u200Cها';
      }
      return match[0]!;
    },
  );
  if (lexicon != null) text = _repairNonJoiners(text, lexicon);
  return text;
}

/// Enclitics Persian writes attached to the previous word.
const _clitics = {
  'ها',
  'های',
  'هایی',
  'تر',
  'ترین',
  'ام',
  'ات',
  'اش',
  'مان',
  'تان',
  'شان',
};

final _persianToken = RegExp(r'^[\u0600-\u06FF\u200C]+$');

/// Merges a clitic into its host and fixes a missing or stray non-joiner only
/// when the dictionary knows exactly one spelling.
String _repairNonJoiners(String text, PersianLexicon lexicon) {
  final words = text.split(' ');
  final merged = <String>[];
  for (var i = 0; i < words.length; i++) {
    final word = words[i];
    if (i + 1 < words.length && _clitics.contains(words[i + 1])) {
      final attached = '$word\u200C${words[i + 1]}';
      if (_persianToken.hasMatch(word) && lexicon.isKnown(attached)) {
        merged.add(attached);
        i++;
        continue;
      }
    }
    merged.add(word);
  }
  for (var i = 0; i < merged.length; i++) {
    final token = merged[i];
    if (!_persianToken.hasMatch(token) || lexicon.isKnown(token)) continue;
    final variants = lexicon.knownVariants(token);
    if (variants.length == 1) merged[i] = variants.single;
  }
  return merged.join(' ');
}

bool isDuplicateTranscript({
  required String candidate,
  required int startMs,
  required int endMs,
  required List<(int, int, String)> emitted,
}) {
  final candidateTokens = candidate
      .split(' ')
      .where((token) => token.isNotEmpty)
      .toSet();
  return emitted.any((item) {
    final overlaps =
        item.$1 < endMs + kAsrDuplicateWindowMs &&
        item.$2 > startMs - kAsrDuplicateWindowMs;
    if (!overlaps) return false;
    final previous = item.$3;
    if (previous == candidate) return true;
    // Only a candidate that adds nothing is a duplicate. A longer one that
    // merely contains the earlier line carries new words and must be kept.
    if (candidate.length >= kAsrDuplicateMinChars &&
        previous.contains(candidate)) {
      return true;
    }
    final previousTokens = previous
        .split(' ')
        .where((token) => token.isNotEmpty)
        .toSet();
    if (candidateTokens.length < 3 || previousTokens.length < 3) return false;
    // Share of the CANDIDATE's own words already said; a candidate with many
    // new words is never dropped just because it repeats an old line.
    final shared = candidateTokens.intersection(previousTokens).length;
    return shared / candidateTokens.length >= kAsrDuplicateTokenRatio;
  });
}

/// Adds bounded two-sided context around a VAD segment without changing its
/// timeline.
///
/// Silero emits a segment only after its speech probability crosses the
/// threshold. That can clip the first phoneme of an utterance, especially the
/// first utterance in a file. Shenava's CTC export is full-context/offline, so
/// a short look-ahead also prevents the first chunk from being decoded with
/// too little right context. The recognizer gets bounded context while
/// timestamps remain tied to the actual VAD segment.
({Float32List samples, int startSample}) addAsrContext({
  required Float32List speech,
  required int speechStartSample,
  required int speechEndSample,
  required Float32List availableContext,
  required int availableContextStartSample,
  int preRollSamples = kAsrPreRollSamples,
  int postRollSamples = kAsrPostRollSamples,
}) {
  if (speech.isEmpty || (preRollSamples <= 0 && postRollSamples <= 0)) {
    return (samples: speech, startSample: speechStartSample);
  }

  final requestedStart = speechStartSample - preRollSamples;
  final contextEnd = availableContextStartSample + availableContext.length;
  final prefixStart = math.max(requestedStart, availableContextStartSample);
  final prefixEnd = math.min(speechStartSample, contextEnd);
  final prefixLength = math.max(0, prefixEnd - prefixStart);
  final missingLength = math.max(0, preRollSamples - prefixLength);
  final suffixStart = math.max(speechEndSample, availableContextStartSample);
  final suffixEnd = math.min(speechEndSample + postRollSamples, contextEnd);
  final suffixLength = math.max(0, suffixEnd - suffixStart);
  final output = Float32List(
    missingLength + prefixLength + speech.length + suffixLength,
  );

  // Missing context occurs only at the beginning of a file or when the
  // bounded history no longer reaches far enough back. Silence is safer than
  // shifting real speech or changing the recognized timeline.
  var outputOffset = missingLength;
  if (prefixLength > 0) {
    final sourceOffset = prefixStart - availableContextStartSample;
    output.setRange(
      outputOffset,
      outputOffset + prefixLength,
      availableContext,
      sourceOffset,
    );
    outputOffset += prefixLength;
  }
  output.setRange(outputOffset, outputOffset + speech.length, speech);
  outputOffset += speech.length;
  if (suffixLength > 0) {
    final sourceOffset = suffixStart - availableContextStartSample;
    output.setRange(
      outputOffset,
      outputOffset + suffixLength,
      availableContext,
      sourceOffset,
    );
  }
  return (samples: output, startSample: math.max(0, requestedStart));
}

/// Backwards-compatible helper for callers that only need look-back context.
({Float32List samples, int startSample}) addAsrPreRoll({
  required Float32List speech,
  required int speechStartSample,
  required Float32List availableContext,
  required int availableContextStartSample,
  int preRollSamples = kAsrPreRollSamples,
}) => addAsrContext(
  speech: speech,
  speechStartSample: speechStartSample,
  speechEndSample: speechStartSample + speech.length,
  availableContext: availableContext,
  availableContextStartSample: availableContextStartSample,
  preRollSamples: preRollSamples,
  postRollSamples: 0,
);

Float32List appendSamples(Float32List first, Float32List second) {
  if (first.isEmpty) return second;
  if (second.isEmpty) return first;
  final output = Float32List(first.length + second.length);
  output.setRange(0, first.length, first);
  output.setRange(first.length, output.length, second);
  return output;
}

Float32List tailSamples(Float32List samples, int maxLength) {
  if (samples.length <= maxLength) return samples;
  return Float32List.sublistView(samples, samples.length - maxLength);
}

/// Raises quiet PCM audio before VAD/ASR without amplifying digital silence.
///
/// Sherpa models expect normalized float samples. Phone microphones can
/// legitimately produce speech around RMS .005-.02, which is below the
/// effective operating range of a VAD tuned for normal recordings.
Float32List normalizeQuietAudio(Float32List input) {
  if (input.isEmpty) return input;
  // Remove microphone DC offset. It wastes model dynamic range and can make
  // VAD treat a silent channel as continuous low-level speech.
  var mean = 0.0;
  for (final sample in input) {
    mean += sample;
  }
  mean /= input.length;
  var sumSquares = 0.0;
  var peak = 0.0;
  for (final sample in input) {
    final centered = sample - mean;
    sumSquares += centered * centered;
    final abs = centered.abs();
    if (abs > peak) peak = abs;
  }
  final rms = math.sqrt(sumSquares / input.length);
  if (rms < 0.001 || peak == 0) return input;
  final gain = math.min(kMaxQuietGain, kTargetSpeechRms / rms);
  if (gain <= 1.05) return input;
  final output = Float32List(input.length);
  for (var i = 0; i < input.length; i++) {
    output[i] = ((input[i] - mean) * gain).clamp(-1.0, 1.0).toDouble();
  }
  return output;
}
