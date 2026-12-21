import 'dart:typed_data';

import '../speaker/speaker_labeler.dart';
import 'inline_sound_events.dart';
import 'live_asr_engine.dart';

/// TinyASR commits words after their audio. Retain a bounded sample window
/// in the decoder isolate, never a pointer into the native input arena.
class TimedSpeakerWindow {
  TimedSpeakerWindow(this.labeler, {int seconds = 60})
    : _audio = Float32List(seconds * 16000);

  final UtteranceLabeler labeler;
  final Float32List _audio;
  int _count = 0;

  void append(Float32List samples) {
    var offset = 0;
    while (offset < samples.length) {
      final index = _count % _audio.length;
      final size = (samples.length - offset).clamp(0, _audio.length - index);
      _audio.setRange(index, index + size, samples, offset);
      offset += size;
      _count += size;
    }
  }

  /// Keep the decoder's token spacing, including joined word pieces.
  List<LiveUtterance> split(
    List<TimedWord> words,
    List<bool> joined,
    int endMs,
  ) {
    final start = words.first.startMs * 16;
    final length = endMs * 16 - start;
    if (length <= 0 || start < _count - _audio.length || endMs * 16 > _count) {
      return [];
    }
    final speech = Float32List(length);
    final index = start % _audio.length;
    final first = length.clamp(0, _audio.length - index);
    speech.setRange(0, first, _audio, index);
    speech.setRange(first, length, _audio);
    final parts = labeler.label(speech, startMs: words.first.startMs);
    if (parts.isEmpty) return [];
    final result = <LiveUtterance>[];
    var partIndex = 0;
    var from = 0;
    for (var i = 1; i <= words.length; i++) {
      var next = partIndex;
      if (i < words.length) {
        if (joined[i]) continue;
        while (next + 1 < parts.length &&
            words[i].startMs >= parts[next + 1].startMs) {
          next++;
        }
        if (next == partIndex) continue;
      }
      final part = parts[partIndex];
      final text = StringBuffer(words[from].text);
      for (var j = from + 1; j < i; j++) {
        if (!joined[j]) text.write(' ');
        text.write(words[j].text);
      }
      result.add(
        LiveUtterance(
          startMs: words[from].startMs,
          endMs: i == words.length ? endMs : words[i].startMs,
          words: words.sublist(from, i),
          text: text.toString(),
          speaker: part.speakers.first,
          speaker2: part.speakers.length > 1 ? part.speakers[1] : null,
          overlap: part.overlap,
          speakerConfidence: part.confidence,
          nativeTimestamps: true,
        ),
      );
      from = i;
      partIndex = next;
    }
    return result;
  }
}
