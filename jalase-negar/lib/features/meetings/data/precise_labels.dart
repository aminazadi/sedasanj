import 'dart:math' as math;

import '../../../core/speaker/overlap_planner.dart';
import '../../../core/speaker/speaker_matcher.dart';
import 'meeting.dart';

/// Result of whole-recording diarization (layer B): who the global speaker
/// clusters are, and when each one talks.
class PreciseAnalysis {
  const PreciseAnalysis({required this.turns, required this.identities});

  /// Speaker turns in milliseconds from the start of the recording; the
  /// speaker is a global cluster number (consistent across the whole file).
  final List<SpeakerTurn> turns;

  /// Cluster number to the enrolled person it matched, or "Unknown N".
  final Map<int, SpeakerIdentity> identities;
}

/// How much of a line a speaker must cover to be named for it, and how long a
/// second voice must be heard to make the line an overlap.
const double kPreciseMinShare = 0.3;
const int kPreciseMinOverlapMs = 500;

/// Re-labels the lines of a meeting from a whole-recording analysis.
///
/// * A line the user labelled by hand is never touched.
/// * The text and times stay as they are; only who spoke changes.
/// * A line mostly covered by one cluster gets that speaker; a second cluster
///   heard for at least [kPreciseMinOverlapMs] makes it an overlap line with
///   both names.
/// * A line the analysis does not cover keeps its live label.
List<Segment> applyPreciseLabels(
  List<Segment> segments,
  PreciseAnalysis analysis,
) {
  final turns = [...analysis.turns]
    ..sort((a, b) => a.startMs.compareTo(b.startMs));
  final order = List<int>.generate(segments.length, (i) => i)
    ..sort((a, b) => segments[a].startMs.compareTo(segments[b].startMs));
  final result = [...segments];
  final active = <SpeakerTurn>[];
  var next = 0;
  for (final i in order) {
    final segment = segments[i];
    active.removeWhere((turn) => turn.endMs <= segment.startMs);
    while (next < turns.length && turns[next].startMs < segment.endMs) {
      final turn = turns[next++];
      if (turn.endMs > segment.startMs) active.add(turn);
    }
    result[i] = _relabel(segment, active, analysis.identities);
  }
  return result;
}

Segment _relabel(
  Segment s,
  List<SpeakerTurn> turns,
  Map<int, SpeakerIdentity> identities,
) {
  if (s.speakerManual) return s;
  final span = s.endMs - s.startMs;
  if (span <= 0) return s;

  final byCluster = <int, int>{};
  for (final t in turns) {
    final from = t.startMs > s.startMs ? t.startMs : s.startMs;
    final to = t.endMs < s.endMs ? t.endMs : s.endMs;
    if (to > from) {
      byCluster[t.speaker] = (byCluster[t.speaker] ?? 0) + (to - from);
    }
  }
  if (byCluster.isEmpty) return s;
  final ranked = byCluster.entries.toList()
    ..sort((a, b) => b.value.compareTo(a.value));
  final top = ranked.first;
  final first = identities[top.key];
  if (first == null || top.value < span * kPreciseMinShare) return s;

  SpeakerIdentity? second;
  for (final entry in ranked.skip(1)) {
    if (entry.value < kPreciseMinOverlapMs) break;
    final candidate = identities[entry.key];
    if (candidate == null || candidate.key == first.key) continue;
    final common = <(int, int)>[];
    for (final a in turns.where((turn) => turn.speaker == top.key)) {
      for (final b in turns.where((turn) => turn.speaker == entry.key)) {
        final from = [s.startMs, a.startMs, b.startMs].reduce(math.max);
        final to = [s.endMs, a.endMs, b.endMs].reduce(math.min);
        if (to > from) common.add((from, to));
      }
    }
    common.sort((a, b) => a.$1.compareTo(b.$1));
    var end = s.startMs;
    var duration = 0;
    for (final (from, to) in common) {
      if (to <= end) continue;
      duration += to - math.max(from, end);
      end = to;
    }
    if (duration >= kPreciseMinOverlapMs) {
      second = candidate;
      break;
    }
  }

  final share = top.value / span;
  var confidence = (first.confidence * share.clamp(0.0, 1.0)).round();
  if (second != null) {
    confidence = confidence < 45 ? confidence : 45;
    if (second.confidence < confidence) confidence = second.confidence;
  }
  return Segment(
    channel: s.channel,
    startMs: s.startMs,
    endMs: s.endMs,
    text: s.text,
    confidence: s.confidence,
    timestampSource: s.timestampSource,
    source: s.source,
    speaker: first.name,
    speakerPersonId: first.personId,
    speaker2: second?.name,
    speaker2PersonId: second?.personId,
    overlap: second != null,
    speakerConfidence: confidence,
  );
}
