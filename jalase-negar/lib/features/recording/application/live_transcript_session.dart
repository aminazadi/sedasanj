import 'dart:async';

import 'package:flutter/foundation.dart';

import '../../../core/asr/asr_identity.dart';
import '../../../core/asr/consolidate.dart';
import '../../../core/audio/channel_ownership.dart';
import '../../../core/asr/inline_sound_events.dart';
import '../../../core/asr/live_asr_engine.dart';
import '../../../core/asr/transcriber.dart'
    show AsrSegmenter, autoCorrectPersianText;
import '../../../core/speaker/speaker_matcher.dart';
import '../../../core/text/persian_lexicon.dart';
import '../../meetings/data/meeting.dart';
import '../../meetings/data/transcript_store.dart';

enum LivePhase {
  /// Live transcription is not running (disabled, or the models are missing).
  off,

  /// The model is loading; audio is already being kept for it.
  preparing,

  listening,

  /// Decoding is further behind the microphone than it should be.
  lagging,

  /// The engine stopped; the recording itself continues.
  failed,
}

class LiveTranscriptState {
  const LiveTranscriptState({
    this.phase = LivePhase.off,
    this.lines = const [],
    this.speaking = false,
    this.note,
    this.skipped = 0,
    this.lastSpeaker,
  });

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    if (other is! LiveTranscriptState) return false;
    return phase == other.phase &&
        speaking == other.speaking &&
        note == other.note &&
        skipped == other.skipped &&
        lastSpeaker == other.lastSpeaker &&
        listEquals(lines, other.lines);
  }

  @override
  int get hashCode => Object.hash(
    phase,
    speaking,
    note,
    skipped,
    lastSpeaker,
    Object.hashAll(lines),
  );

  final LivePhase phase;

  /// Finished utterances in time order (the latest [LiveTranscriptSession.maxLines]).
  final List<String> lines;

  /// A voice is being heard right now, its text not finished yet.
  final bool speaking;

  /// Persian explanation of the current phase, when one is useful.
  final String? note;

  /// Speech spans left out because decoding fell behind.
  final int skipped;
  final String? lastSpeaker;

  LiveTranscriptState copyWith({
    LivePhase? phase,
    List<String>? lines,
    bool? speaking,
    String? note,
    bool clearNote = false,
    int? skipped,
    String? lastSpeaker,
  }) => LiveTranscriptState(
    phase: phase ?? this.phase,
    lines: lines ?? this.lines,
    speaking: speaking ?? this.speaking,
    note: clearNote ? null : (note ?? this.note),
    skipped: skipped ?? this.skipped,
    lastSpeaker: lastSpeaker ?? this.lastSpeaker,
  );
}

/// Owns one recording's live transcription: feeds the engine, mirrors its
/// output into [state] for the screen, writes utterances to the database while
/// the meeting is recorded, and saves the transcript when recording stops.
///
/// Nothing here may disturb the recording: engine and database errors only
/// change [state].
/// How often a revised partial caption may replace the line already shown.
const _previewThrottle = Duration(milliseconds: 120);

class LiveTranscriptSession {
  LiveTranscriptSession({
    required this.engine,
    required this.store,
    required this.meetingId,
    required this.modelId,
    this.maxLines = 300,
    this.persistInterval = const Duration(seconds: 2),
    this.persistDelay = const Duration(seconds: 6),
    this.ownership,
    this.lexicon,
  });

  /// Microphone owners. When it names someone for a line, that person is the
  /// speaker and voice recognition is not used for the line.
  final ChannelOwnership? ownership;

  /// Persian spelling data for the autocorrect layer; null keeps the
  /// dictionary-free rules.
  final PersianLexicon? lexicon;

  final LiveAsrEngine engine;
  final TranscriptStore store;
  final String meetingId;
  final String modelId;
  final int maxLines;
  final Duration persistInterval;

  /// A finished line waits this long before it is written to the database,
  /// because a sound found in it (laughter, a cough) is reported a few seconds
  /// after the speech and is written into that line. The stop-time rewrite
  /// always has everything.
  final Duration persistDelay;

  final ValueNotifier<LiveTranscriptState> state = ValueNotifier(
    const LiveTranscriptState(phase: LivePhase.preparing),
  );

  bool _voiceDetected = false;
  String _preview = '';
  String _previewPending = '';
  Timer? _previewTimer;

  /// Coalesces partial captions: a hypothesis that keeps being revised should
  /// not make the line flicker, so the newest corrected text is applied at
  /// most once per [_previewThrottle] (the first caption still shows at once).
  void _showPreview(String text) {
    _previewPending = autoCorrectPersianText(text, lexicon: lexicon);
    if (_previewTimer == null) _flushPreview();
  }

  void _flushPreview() {
    _previewTimer = null;
    if (_preview == _previewPending) return;
    _preview = _previewPending;
    // Streaming recognizers can emit previews without separate VAD events.
    state.value = state.value.copyWith(
      lines: _renderLines(),
      speaking: _voiceDetected || _preview.isNotEmpty,
    );
    _previewTimer = Timer(_previewThrottle, _flushPreview);
  }

  void _clearPreview() {
    _previewTimer?.cancel();
    _previewTimer = null;
    _previewPending = '';
    _preview = '';
  }

  final List<LiveUtterance> _utterances = [];
  final List<SoundMark> _marks = [];

  /// Indexes into [_utterances] not yet written, with the time they arrived.
  final List<(int, DateTime)> _unsaved = [];
  StreamSubscription<LiveEvent>? _events;
  Timer? _persistTimer;
  Future<void> _writes = Future.value();
  bool _identityWritten = false;
  bool _stopped = false;

  Future<void> start() async {
    _events = engine.events.listen(_onEvent);
    _persistTimer = Timer.periodic(persistInterval, (_) => _persist());
    await engine.start();
  }

  void feed(Uint8List pcm16) {
    if (_stopped) return;
    engine.feed(pcm16);
  }

  /// Pause or interruption: finish the sentence in progress.
  void pause() {
    if (_stopped) return;
    engine.flush();
  }

  /// Finishes the transcript: waits for the engine to drain, saves what is
  /// left, and replaces the per-utterance rows with merged turns. Never throws.
  Future<void> stop() async {
    if (_stopped) return;
    _stopped = true;
    try {
      await engine.stop();
    } catch (_) {
      // The engine reports its own failures; keep the text that arrived.
    }
    _settleSpeakers();
    _persistTimer?.cancel();
    await _events?.cancel();
    try {
      _persist(force: true);
      await _writes;
      final turns = consolidateSegments(_finalTurns());
      if (turns.isNotEmpty) {
        await store.replaceSegments(meetingId, [
          for (final turn in turns)
            Segment(
              channel: turn.channel,
              startMs: turn.startMs,
              endMs: turn.endMs,
              text: turn.text,
              confidence: turn.confidence,
              timestampSource:
                  turn.timestampSource ?? TimestampSource.sileroVad,
              speaker: turn.speaker,
              speakerPersonId: turn.speakerPersonId,
              speaker2: turn.speaker2,
              speaker2PersonId: turn.speaker2PersonId,
              overlap: turn.overlap,
              speakerConfidence: turn.speakerConfidence,
              speakerManual: turn.speakerManual,
            ),
        ]);
      }
    } catch (_) {
      // Keep the rows already appended.
    }
    final current = state.value;
    state.value = current.copyWith(
      phase: current.phase == LivePhase.failed
          ? LivePhase.failed
          : LivePhase.off,
      speaking: false,
    );
  }

  Future<void> dispose() async {
    _stopped = true;
    _persistTimer?.cancel();
    _previewTimer?.cancel();
    await _events?.cancel();
    await engine.dispose();
  }

  void _onEvent(LiveEvent event) {
    if (event is! LiveSpeechState) debugPrint('JN-LIVE: ${event.runtimeType}');
    final current = state.value;
    switch (event) {
      case LiveReady():
        state.value = current.copyWith(
          phase: LivePhase.listening,
          clearNote: true,
        );
      case LivePreview():
        _showPreview(event.text);
      case LiveUtterance():
        _clearPreview();
        _utterances.add(_withOwners(event));
        _unsaved.add((_utterances.length - 1, DateTime.now()));
        state.value = current.copyWith(
          lines: _renderLines(),
          speaking: _voiceDetected,
          lastSpeaker: _utterances.last.speaker?.name ?? '',
        );
      case LiveSoundEvent():
        // A sound is written inside the line of whoever was speaking, at the
        // word where it happened; only a sound far from any speech gets a line
        // of its own (see placeSoundMarks).
        _marks.add(
          SoundMark(
            startMs: event.startMs,
            endMs: event.endMs,
            marker: event.text,
          ),
        );
        state.value = current.copyWith(lines: _renderLines());
      case LiveSpeakersUnavailable():
        state.value = current.copyWith(
          note:
              'ضبط ادامه دارد. برای تفکیک گویندگان مدل شناسایی صدا را در بخش «مدل‌ها» بررسی کنید. ($kLiveSpeakersUnavailableCode)',
        );
      case LiveSoundEventsUnavailable():
        state.value = current.copyWith(
          note:
              'متن گفتار ادامه دارد، ولی خنده، گریه و صداهای مشابه در متن نوشته نمی‌شوند. مدل «تشخیص صداهای انسانی» را در بخش «مدل‌ها» دوباره دانلود کنید. ($kSoundEventsUnavailableCode)',
        );
      case LiveSkipped():
        state.value = current.copyWith(
          skipped: current.skipped + 1,
          note:
              'گوشی از گفتار عقب افتاد و بخشی از متن زنده جا ماند. برای شنیدن آن، فایل جلسه را پخش کنید. ($kIncompleteLiveTranscriptCode)',
        );
      case LiveRecovered():
        final remaining = current.skipped > 0 ? current.skipped - 1 : 0;
        state.value = current.copyWith(
          skipped: remaining,
          clearNote:
              remaining == 0 &&
              (current.note?.contains(kIncompleteLiveTranscriptCode) ?? false),
        );
      case LiveSpeechState():
        _voiceDetected = event.speaking;
        state.value = current.copyWith(
          speaking: _voiceDetected || _preview.isNotEmpty,
        );
      case LiveLagState():
        if (current.phase == LivePhase.failed) return;
        state.value = current.copyWith(
          phase: event.lagging ? LivePhase.lagging : LivePhase.listening,
          note: event.lagging
              ? 'متن زنده کمی عقب است؛ ضبط بدون مشکل ادامه دارد.'
              : null,
          clearNote: !event.lagging,
        );
      case LiveFailure():
        _clearPreview();
        final note =
            '${event.message} برای شنیدن بخش‌های ثبت‌نشده، فایل جلسه را پخش کنید. ($kIncompleteLiveTranscriptCode)';
        if (event.fatal) {
          state.value = current.copyWith(
            phase: LivePhase.failed,
            lines: _renderLines(),
            speaking: false,
            note: 'ضبط ادامه دارد. $note',
          );
        } else {
          state.value = current.copyWith(
            note: note,
            speaking: _voiceDetected,
            lines: _renderLines(),
          );
        }
      case LiveDone():
        break;
    }
  }

  /// Rewrites the live names with the final ones the engine settled when the
  /// recording ended: unknown voices that turned out to be the same voice are
  /// merged, and ones the whole meeting supports become an enrolled person.
  /// Lines whose speaker came from the channel owner are left alone.
  void _settleSpeakers() {
    if (engine is! SpeakerReconcilingEngine) return;
    final identities = (engine as SpeakerReconcilingEngine).reconciledSpeakers;
    if (identities.isEmpty) return;
    for (var i = 0; i < _utterances.length; i++) {
      final u = _utterances[i];
      if (u.speakerManual) continue;
      final speaker = _settled(u.speaker, identities);
      final speaker2 = _settled(u.speaker2, identities);
      final same =
          speaker != null && speaker2 != null && speaker.key == speaker2.key;
      _utterances[i] = LiveUtterance(
        startMs: u.startMs,
        endMs: u.endMs,
        text: u.text,
        words: u.words,
        nativeTimestamps: u.nativeTimestamps,
        speaker: speaker,
        speaker2: same ? null : speaker2,
        overlap: same ? false : u.overlap,
        speakerConfidence: u.speakerConfidence,
        speakerManual: u.speakerManual,
      );
    }
  }

  SpeakerIdentity? _settled(
    SpeakerIdentity? identity,
    Map<String, SpeakerIdentity> identities,
  ) {
    if (identity == null || identity.known) return identity;
    return identities[identity.name] ?? identity;
  }

  LiveUtterance _withOwners(LiveUtterance u) {
    final owners = ownership?.ownersOf(u.startMs, u.endMs);
    if (owners == null) return u;
    return LiveUtterance(
      startMs: u.startMs,
      endMs: u.endMs,
      text: u.text,
      words: u.words,
      nativeTimestamps: u.nativeTimestamps,
      speaker: owners.first,
      speaker2: owners.second,
      overlap: owners.second != null,
      speakerConfidence: 100,
      speakerManual: true,
    );
  }

  List<SpeechSpan> get _spans => [
    for (final u in _utterances)
      SpeechSpan(
        startMs: u.startMs,
        endMs: u.endMs,
        text: u.text,
        words: u.words,
      ),
  ];

  Segment _segmentOf(LiveUtterance u, String text) => Segment(
    channel: 0,
    startMs: u.startMs,
    endMs: u.endMs,
    text: autoCorrectPersianText(text, lexicon: lexicon),
    timestampSource: u.nativeTimestamps
        ? TimestampSource.native
        : TimestampSource.sileroVad,
    speaker: u.speaker?.name,
    speakerPersonId: u.speaker?.personId,
    speaker2: u.speaker2?.name,
    speaker2PersonId: u.speaker2?.personId,
    overlap: u.overlap,
    speakerConfidence: u.speakerConfidence,
    speakerManual: u.speakerManual,
  );

  /// The lines shown on screen, in time order: every utterance with its
  /// sounds written inside it, and the few sounds that stand alone.
  List<String> _renderLines() {
    final placement = placeSoundMarks(_spans, _marks);
    final rows = <(int, String)>[];
    for (var i = 0; i < _utterances.length; i++) {
      final u = _utterances[i];
      final segment = _segmentOf(u, placement.texts[i]);
      // The panel shows `Name: text`; a line spoken over another voice is
      // marked so it is read with care.
      rows.add((
        u.startMs,
        u.overlap ? '${segment.labeledText} (هم‌زمان)' : segment.labeledText,
      ));
    }
    for (final loose in placement.loose) {
      rows.add((
        loose.startMs,
        autoCorrectPersianText(loose.text, lexicon: lexicon),
      ));
    }
    rows.sort((a, b) => a.$1.compareTo(b.$1));
    final lines = [
      for (final row in rows) row.$2,
      if (_preview.isNotEmpty) _preview,
    ];
    if (lines.length > maxLines) {
      lines.removeRange(0, lines.length - maxLines);
    }
    return lines;
  }

  /// Every turn of the finished recording, sounds included, for the merge
  /// into readable lines.
  List<AsrTurn> _finalTurns() {
    final placement = placeSoundMarks(_spans, _marks);
    return [
      for (var i = 0; i < _utterances.length; i++)
        AsrTurn(
          channel: 0,
          startMs: _utterances[i].startMs,
          endMs: _utterances[i].endMs,
          text: autoCorrectPersianText(placement.texts[i], lexicon: lexicon),
          timestampSource: _utterances[i].nativeTimestamps
              ? TimestampSource.native
              : TimestampSource.sileroVad,
          speaker: _utterances[i].speaker?.name,
          speakerPersonId: _utterances[i].speaker?.personId,
          speaker2: _utterances[i].speaker2?.name,
          speaker2PersonId: _utterances[i].speaker2?.personId,
          overlap: _utterances[i].overlap,
          speakerConfidence: _utterances[i].speakerConfidence,
          speakerManual: _utterances[i].speakerManual,
        ),
      for (final loose in placement.loose)
        AsrTurn(
          channel: 0,
          startMs: loose.startMs,
          endMs: loose.endMs,
          text: autoCorrectPersianText(loose.text, lexicon: lexicon),
          timestampSource: TimestampSource.sileroVad,
        ),
    ];
  }

  /// Queues the utterances that have waited [persistDelay] (all of them when
  /// [force]). Writes are chained so rows land in order and a slow disk never
  /// overlaps two transactions.
  void _persist({bool force = false}) {
    if (_unsaved.isEmpty) return;
    final now = DateTime.now();
    final due = [
      for (final item in _unsaved)
        if (force || now.difference(item.$2) >= persistDelay) item,
    ];
    if (due.isEmpty) return;
    _unsaved.removeWhere(due.contains);
    final placement = placeSoundMarks(_spans, _marks);
    final batch = [
      for (final item in due)
        _segmentOf(_utterances[item.$1], placement.texts[item.$1]),
    ];
    _writes = _writes.then((_) async {
      try {
        if (!_identityWritten) {
          await store.setAsrIdentity(
            meetingId,
            buildAsrIdentity(
              modelId: modelId,
              segmenter: AsrSegmenter.silero,
              live: true,
            ),
          );
          _identityWritten = true;
        }
        await store.appendSegments(meetingId, batch);
      } catch (_) {
        _unsaved.addAll(due);
        _unsaved.sort((left, right) => left.$1.compareTo(right.$1));
      }
    });
  }
}
