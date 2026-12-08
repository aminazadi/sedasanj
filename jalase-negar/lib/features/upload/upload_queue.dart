import 'dart:io';
import 'dart:math';

import 'package:crypto/crypto.dart';

import '../../core/platform/api_client.dart';
import '../meetings/data/attendee.dart';
import '../meetings/data/meeting.dart';

/// A closed WAV chunk waiting for (or already past) upload.
class UploadChunk {
  const UploadChunk({
    required this.seq,
    required this.path,
    required this.startMs,
    required this.endMs,
    required this.status,
    required this.attempts,
    this.sha256,
    this.nextAttemptAt,
    this.deviceText,
  });

  final int seq;
  final String path;
  final int startMs;
  final int endMs;

  /// `pending`, `sent` or `failed` (terminal: the server rejected the chunk).
  final String status;
  final int attempts;
  final String? sha256;

  /// Epoch milliseconds before which the chunk is not retried.
  final int? nextAttemptAt;
  final String? deviceText;
}

/// Persistence the queue needs; implemented by the meeting repository.
abstract class UploadStore {
  /// Meetings this queue may send.  With [accountId], only that account's
  /// recordings are returned, so switching accounts never sends the old one's.
  Future<List<Meeting>> uploadableMeetings({String? accountId});
  Future<List<UploadChunk>> chunks(String meetingId);
  Future<void> updateChunk(
    String meetingId,
    int seq, {
    String? status,
    int? attempts,
    int? nextAttemptAt,
    String? lastError,
    String? sha256,
  });
  Future<List<Segment>> segments(String meetingId);
  Future<Meeting?> meeting(String id);
  Future<bool> claimUpload(
    Meeting meeting, {
    String? destination,
    String? origin,
  });
  Future<void> setAudioRetry(
    String id,
    bool pending, {
    String? error,
    bool submitted = false,
  });

  /// People chosen as present when the meeting was recorded.
  Future<List<Attendee>> attendees(String meetingId);

  /// Targeted writes: the recorder updates the same row while a meeting is
  /// still being captured, so the queue must never rewrite whole rows.
  Future<void> setRemoteMeetingId(String id, String remoteId);
  Future<void> setStatus(String id, MeetingStatus status, {String? error});
  Future<void> setSendText(String id, bool send);

  /// Meetings already on SedaSanj whose edited text the server has not taken.
  Future<List<Meeting>> textSyncPendingMeetings();
  Future<void> setTextSyncPending(String id, bool pending, {int? revision});

  /// Meetings deleted on the phone that still have to be deleted on the server.
  Future<List<String>> pendingServerDeletes({int limit, String? accountId});
  Future<void> clearServerDelete(String remoteMeetingId);
}

final _activeTranscriptSends = <String>{};

/// The editor and the queue share one sender so an older upload cannot overtake
/// its replacement. A skipped send leaves the durable edit for the next pass.
Future<bool> syncMeetingTranscript({
  required UploadStore store,
  required MeetingUploadApi api,
  required Meeting meeting,
  required List<Segment> segments,
  required int revision,
}) async {
  final remoteId = meeting.remoteMeetingId;
  if (remoteId == null || !_activeTranscriptSends.add(meeting.id)) return false;
  try {
    final current = await store.meeting(meeting.id);
    if (current?.textRevision != revision || current?.textSyncPending != true) {
      return false;
    }
    await api.putTranscript(
      meetingId: remoteId,
      segments: [
        for (final segment in segments)
          if (segment.text.trim().isNotEmpty) segment,
      ],
      asrIdentity: meeting.asrIdentity,
    );
    await store.setTextSyncPending(meeting.id, false, revision: revision);
    await store.setStatus(meeting.id, MeetingStatus.processing);
    return true;
  } finally {
    _activeTranscriptSends.remove(meeting.id);
  }
}

/// What a pass of the queue learned; the controller turns it into UI state
/// and the next wake-up.
class UploadOutcome {
  const UploadOutcome({
    this.needsReconnect = false,
    this.creditExhausted = false,
    this.nextWake,
    this.lastError,
  });

  final bool needsReconnect;
  final bool creditExhausted;
  final Duration? nextWake;
  final String? lastError;
}

Duration uploadBackoff(int attempts, Random random) {
  final base = min(300, 2 * pow(2, attempts.clamp(0, 10)).toInt());
  return Duration(
    milliseconds: (base * 1000 * (1 + random.nextDouble() * 0.25)).round(),
  );
}

/// Sends a meeting to SedaSanj: the audio as WAV chunks while it records (kept
/// for playback in the panel, never transcribed there) and, once recording
/// ends, the on-device transcript that the minutes are built from. Follows
/// server-side processing afterwards. Every step is driven by the stored
/// state, so a killed app or a lost connection simply resumes on the next pass.
class UploadQueue {
  UploadQueue({
    required this.store,
    required this.api,
    this.appVersion = '2.0.0',
    this.concurrency = 2,
    this.workspace = kWorkspacePrimary,
    this.accountId,
    this.destination,
    this.origin,
    this.prepareAudio,
    Random? random,
    DateTime Function()? now,
  }) : _random = random ?? Random(),
       _now = now ?? DateTime.now;

  final UploadStore store;
  final MeetingUploadApi api;
  final String appVersion;
  final int concurrency;

  /// Only meetings of this workspace are sent with this queue's key.
  final String workspace;

  /// Only meetings of this server account are sent with this queue's key.
  final String? accountId;
  final String? destination;
  final String? origin;
  final Future<void> Function(Meeting)? prepareAudio;
  final Random _random;
  final DateTime Function() _now;

  bool owns(Meeting meeting) =>
      meeting.workspace == workspace &&
      (accountId == null || meeting.accountId == accountId) &&
      (origin == null ||
          meeting.sendOrigin == null ||
          meeting.sendOrigin == origin) &&
      (destination == null
          ? workspace != kWorkspaceOrg
          : meeting.destination == destination ||
                (workspace == kWorkspacePrimary &&
                    meeting.destination == null));

  Future<UploadOutcome> processOnce() async {
    var needsReconnect = false;
    var creditExhausted = false;
    Duration? wake;
    String? lastError;

    void wakeIn(Duration d) {
      if (wake == null || d < wake!) wake = d;
    }

    // Deletions first: a meeting the user removed must not stay on the server
    // just because the phone was offline when they removed it. Only personal
    // meetings are queued; an organization's copy belongs to its panel.
    if (workspace == kWorkspacePrimary) {
      for (final remoteId in await store.pendingServerDeletes(
        limit: 20,
        accountId: accountId,
      )) {
        try {
          await api.deleteMeeting(remoteId);
          await store.clearServerDelete(remoteId);
        } on ApiException catch (e) {
          if (e.requiresReconnect) {
            needsReconnect = true;
            lastError = e.message;
            return UploadOutcome(needsReconnect: true, lastError: lastError);
          }
          wakeIn(uploadBackoff(1, _random));
        }
      }
    }

    for (final meeting in (await store.uploadableMeetings(
      accountId: accountId,
    )).where(owns)) {
      try {
        final result = await _processMeeting(meeting, wakeIn);
        if (result != null) lastError = result;
      } on ApiException catch (e) {
        if (e.requiresReconnect) {
          needsReconnect = true;
          lastError = e.message;
          break;
        }
        if (e.code == 'storage_quota_exceeded') {
          lastError = e.message;
          wakeIn(const Duration(minutes: 15));
          continue;
        }
        if (e.statusCode == 402) {
          creditExhausted = true;
          lastError = e.message;
          wakeIn(const Duration(minutes: 1));
          continue;
        }
        lastError = e.message;
        if (e.retryable) {
          wakeIn(uploadBackoff(1, _random));
        } else if (meeting.audioRetry) {
          await store.setAudioRetry(
            meeting.id,
            false,
            error: '$_audioWarning ${e.message}',
          );
        } else {
          // The server refused this meeting for good; stop retrying it.
          await store.setStatus(
            meeting.id,
            MeetingStatus.failed,
            error: e.message,
          );
        }
      }
    }
    if (!needsReconnect) {
      final retry = await _retryPendingTexts(wakeIn);
      if (retry.needsReconnect) needsReconnect = true;
      lastError = retry.lastError ?? lastError;
    }
    return UploadOutcome(
      needsReconnect: needsReconnect,
      creditExhausted: creditExhausted,
      nextWake: wake,
      lastError: lastError,
    );
  }

  /// Sends edits that could not reach SedaSanj when they were made (offline,
  /// server error). Runs on every pass, so a reconnect delivers them without
  /// the user pressing anything. A refusal for good keeps the edit pending for
  /// the manual retry button instead of looping.
  Future<({bool needsReconnect, String? lastError})> _retryPendingTexts(
    void Function(Duration) wakeIn,
  ) async {
    String? lastError;
    for (final meeting in await store.textSyncPendingMeetings()) {
      if (!owns(meeting)) {
        continue;
      }
      final remoteId = meeting.remoteMeetingId;
      if (remoteId == null) continue;
      try {
        final segments = [
          for (final s in await store.segments(meeting.id))
            if (s.text.trim().isNotEmpty) s,
        ];
        if (segments.isEmpty) continue;
        final sent = await syncMeetingTranscript(
          store: store,
          api: api,
          meeting: meeting,
          segments: segments,
          revision: meeting.textRevision,
        );
        wakeIn(Duration(seconds: sent ? 5 : 1));
      } on ApiException catch (e) {
        if (e.requiresReconnect) {
          return (needsReconnect: true, lastError: e.message);
        }
        lastError = e.message;
        if (e.code == 'meeting_closed') {
          wakeIn(const Duration(seconds: 20));
        } else if (e.statusCode == 402) {
          wakeIn(const Duration(minutes: 1));
        } else if (e.retryable) {
          wakeIn(uploadBackoff(1, _random));
        }
      }
    }
    return (needsReconnect: false, lastError: lastError);
  }

  /// Makes sure the meeting exists on the server and returns its remote id,
  /// creating the session when it has not been uploaded yet. Returns null when
  /// the server rejects it (for example an old app version).
  Future<String?> ensureRemote(Meeting meeting) async {
    if (!owns(meeting)) return null;
    if (meeting.remoteMeetingId != null) return meeting.remoteMeetingId;
    return (await _ensureRemote(meeting))?.remoteMeetingId;
  }

  Future<Meeting?> _ensureRemote(Meeting current) async {
    if (current.remoteMeetingId != null) return current;
    final attendees = await store.attendees(current.id);
    final latest = await store.meeting(current.id);
    if (latest == null || !latest.sendText || !owns(latest)) return null;
    RemoteSession session;
    try {
      session = await api.createSession(
        clientMeetingId: current.id,
        title: current.title,
        startedAt: current.createdAt,
        appVersion: appVersion,
        attendees: attendees,
        outputType: current.outputTypeCode,
        outputTypeInputValues: current.outputTypeInputValues,
      );
    } on ApiException catch (e) {
      if (e.code != 'output_type_not_found' ||
          current.outputTypeCode == kBuiltinOutputType) {
        rethrow;
      }
      await store.setStatus(
        current.id,
        MeetingStatus.failed,
        error:
            'قالب انتخاب‌شده در صداسنج در دسترس نیست؛ نوع جلسه را دوباره انتخاب کنید. (JN-UPL-0003)',
      );
      return null;
    }
    if (await store.meeting(current.id) == null) return null;
    if (session.inputKind != 'text') {
      await store.setStatus(
        current.id,
        MeetingStatus.failed,
        error:
            'این جلسه با نسخه‌ی قدیمی اپ در صداسنج ثبت شده است؛ آن را در پنل ببینید و جلسهٔ جدید ضبط کنید.',
      );
      return null;
    }
    current = current.copyWith(remoteMeetingId: session.meetingId);
    await store.setRemoteMeetingId(current.id, session.meetingId);
    // Sequence numbers alone do not prove the server has the same bytes.
    // Pending chunks replay by checksum through the regular upload endpoint.
    return current;
  }

  /// Returns a user-facing problem text, or null when the pass went fine.
  Future<String?> _processMeeting(
    Meeting meeting,
    void Function(Duration) wakeIn,
  ) async {
    try {
      return await _sendMeeting(meeting, wakeIn);
    } on ApiException catch (e) {
      if (e.code != 'meeting_closed') rethrow;
      final remoteId = (await store.meeting(meeting.id))?.remoteMeetingId;
      if (remoteId == null) rethrow;
      final remote = await api.status(remoteId);
      if (remote.status == 'canceled' &&
          remote.errorCode == 'ingest_abandoned') {
        final resumed = await api.resumeUpload(remoteId);
        final received = resumed.receivedSeqs.toSet();
        for (final chunk in await store.chunks(meeting.id)) {
          if (!received.contains(chunk.seq) && chunk.status == 'sent') {
            await store.updateChunk(
              meeting.id,
              chunk.seq,
              status: 'pending',
              attempts: 0,
              nextAttemptAt: 0,
            );
          }
        }
      } else if (remote.isComplete || remote.status == 'processing') {
        await store.setStatus(meeting.id, MeetingStatus.processing);
      } else if (remote.status != 'receiving') {
        rethrow;
      }
      wakeIn(const Duration(seconds: 1));
      return null;
    }
  }

  Future<String?> _sendMeeting(
    Meeting meeting,
    void Function(Duration) wakeIn,
  ) async {
    final latest = await store.meeting(meeting.id);
    if (latest == null ||
        (!latest.sendText && !latest.audioRetry) ||
        !owns(latest)) {
      return null;
    }
    if (latest.audioRetry && latest.remoteMeetingId != null) {
      return _repairAudio(latest, latest.remoteMeetingId!, wakeIn);
    }
    final live = latest.recordingState == 'recording';
    var current = latest;
    if (current.status == MeetingStatus.processing &&
        current.remoteMeetingId != null) {
      return _followProcessing(current, current.remoteMeetingId!, wakeIn);
    }

    if (!live) await _prepareAudio(current);
    var chunks = await store.chunks(current.id);
    if (live && chunks.isEmpty) return null;

    List<Segment> segments = const [];
    if (!live) {
      segments = [
        for (final s in await store.segments(current.id))
          if (s.text.trim().isNotEmpty) s,
      ];
      if (segments.isEmpty || current.asrIdentity == null) {
        // Nothing to build minutes from (live transcript off, model missing,
        // or silence). Stop trying; the detail screen can send it later.
        // A session created while recording must not stay open on the server.
        if (current.remoteMeetingId != null) {
          try {
            await api.cancel(current.remoteMeetingId!);
          } on Object {
            // Retried by the server's abandoned-upload sweep.
          }
        }
        await store.setSendText(current.id, false);
        return 'برای یکی از جلسه‌ها متنی ساخته نشده بود و چیزی ارسال نشد؛ '
            'رونویسی زنده را در تنظیمات روشن کنید و جلسه‌ی بعد را ضبط کنید.';
      }
    }

    if (!live) {
      if (!await store.claimUpload(
        current,
        destination: destination,
        origin: origin,
      )) {
        return null;
      }
      current = current.copyWith(status: MeetingStatus.uploading);
    }
    if (current.remoteMeetingId == null) {
      final ensured = await _ensureRemote(current);
      if (ensured == null) return null;
      current = ensured;
    }
    final remoteId = current.remoteMeetingId!;

    // Idempotent on the server (same content hash replays), so a retry after
    // a dropped connection is safe.
    if (!live) {
      await api.putTranscript(
        meetingId: remoteId,
        segments: segments,
        asrIdentity: current.asrIdentity,
      );
    }

    final nowMs = _now().millisecondsSinceEpoch;
    final due = [
      for (final c in chunks)
        if (c.status == 'pending' && (c.nextAttemptAt ?? 0) <= nowMs) c,
    ];
    for (final c in chunks) {
      if (c.status == 'pending' && (c.nextAttemptAt ?? 0) > nowMs) {
        wakeIn(Duration(milliseconds: c.nextAttemptAt! - nowMs));
      }
    }

    String? problem;
    ApiException? fatal;
    for (var i = 0; i < due.length; i += concurrency) {
      final batch = due.skip(i).take(concurrency);
      final results = await Future.wait(
        batch.map((c) => _uploadChunk(current, remoteId, c, wakeIn)),
      );
      for (final r in results) {
        if (r == null) continue;
        problem = r.message;
        if (r.requiresReconnect ||
            r.statusCode == 402 ||
            r.code == 'meeting_closed') {
          fatal ??= r;
        }
      }
      if (fatal != null) throw fatal;
    }

    chunks = await store.chunks(current.id);
    final settled = chunks.every((c) => c.status != 'pending');
    if (!live && settled) {
      await _finish(current, remoteId, chunks);
      wakeIn(const Duration(seconds: 5));
    }
    return problem;
  }

  /// Uploads one chunk. Returns the error for the caller to react to, or null.
  Future<ApiException?> _uploadChunk(
    Meeting meeting,
    String remoteId,
    UploadChunk chunk,
    void Function(Duration) wakeIn, {
    bool repair = false,
  }) async {
    try {
      final file = File(chunk.path);
      if (!await file.exists()) {
        await store.updateChunk(
          meeting.id,
          chunk.seq,
          status: 'failed',
          lastError: 'chunk_file_missing',
        );
        return const ApiException(
          message: 'فایل یکی از تکه‌های صدا روی گوشی پیدا نشد.',
        );
      }
      final digest =
          chunk.sha256 ?? (await sha256.bind(file.openRead()).first).toString();
      if (chunk.sha256 == null) {
        await store.updateChunk(meeting.id, chunk.seq, sha256: digest);
      }
      await api.putChunk(
        meetingId: remoteId,
        seq: chunk.seq,
        filePath: chunk.path,
        startMs: chunk.startMs,
        endMs: chunk.endMs,
        sha256: digest,
        deviceText: chunk.deviceText,
        repair: repair,
      );
      await store.updateChunk(meeting.id, chunk.seq, status: 'sent');
      return null;
    } on ApiException catch (e) {
      if (e.requiresReconnect ||
          e.statusCode == 402 ||
          e.code == 'meeting_closed') {
        return e;
      }
      if (e.code == 'meeting_chunk_conflict') {
        await store.updateChunk(
          meeting.id,
          chunk.seq,
          status: 'failed',
          lastError: e.code,
        );
        return e;
      }
      if (e.retryable) {
        final delay = uploadBackoff(chunk.attempts + 1, _random);
        await store.updateChunk(
          meeting.id,
          chunk.seq,
          attempts: chunk.attempts + 1,
          nextAttemptAt: _now().add(delay).millisecondsSinceEpoch,
          lastError: e.code ?? 'http_${e.statusCode ?? 'network'}',
        );
        wakeIn(delay);
        return e;
      }
      await store.updateChunk(
        meeting.id,
        chunk.seq,
        status: 'failed',
        lastError: e.code ?? 'http_${e.statusCode}',
      );
      return e;
    }
  }

  /// Closes the session. Audio that could not be uploaded (a chunk the server
  /// refused or a lost file) is dropped from the count so the text and the
  /// minutes are never held back by it.
  Future<void> _finish(
    Meeting meeting,
    String remoteId,
    List<UploadChunk> chunks,
  ) async {
    final total = _completeChunkCount(chunks);
    final audioMissing =
        total == 0 &&
        (chunks.isNotEmpty || await File(meeting.audioPath).exists());
    try {
      await api.finish(
        meetingId: remoteId,
        endedAt: meeting.createdAt.add(meeting.duration),
        totalChunks: total,
        durationMs: meeting.duration.inMilliseconds,
      );
    } on ApiException catch (e) {
      if (e.code == 'meeting_incomplete_chunks') {
        // The server lost track of some chunks: send them again.
        for (final seq in e.missingSeqs) {
          await store.updateChunk(
            meeting.id,
            seq,
            status: 'pending',
            attempts: 0,
            nextAttemptAt: 0,
          );
        }
        return;
      }
      rethrow;
    }
    await store.setStatus(
      meeting.id,
      MeetingStatus.processing,
      error: audioMissing ? _audioWarning : null,
    );
  }

  int _completeChunkCount(List<UploadChunk> chunks) {
    final sent = {
      for (final chunk in chunks)
        if (chunk.status == 'sent') chunk.seq,
    };
    return sent.length == chunks.length &&
            List.generate(chunks.length, (index) => index).every(sent.contains)
        ? chunks.length
        : 0;
  }

  Future<void> _prepareAudio(Meeting meeting) async {
    try {
      await prepareAudio?.call(meeting);
    } on FileSystemException {
      // The transcript can still finish if the local audio cannot be recovered.
    } on FormatException {
      // Audio corruption is handled by the upload result.
    }
  }

  Future<void> _cleanUploadedChunks(String meetingId) async {
    for (final chunk in await store.chunks(meetingId)) {
      if (chunk.status != 'sent') continue;
      try {
        final file = File(chunk.path);
        if (await file.exists()) await file.delete();
      } on FileSystemException {
        // Cleanup is optional once the server has published the audio.
      }
    }
  }

  Future<String?> _repairAudio(
    Meeting meeting,
    String remoteId,
    void Function(Duration) wakeIn,
  ) async {
    final status = await api.status(remoteId);
    if (status.audioAvailable == true) {
      await store.setAudioRetry(meeting.id, false);
      await _cleanUploadedChunks(meeting.id);
      if (meeting.status == MeetingStatus.processing) {
        wakeIn(const Duration(seconds: 1));
      }
      return null;
    }
    if (meeting.audioRetrySubmitted) {
      if (status.audioErrorCode != null) {
        await store.setAudioRetry(meeting.id, false, error: _audioWarning);
      } else {
        wakeIn(const Duration(seconds: 20));
      }
      return null;
    }
    await _prepareAudio(meeting);
    var chunks = await store.chunks(meeting.id);
    for (final chunk in chunks.where((chunk) => chunk.status == 'pending')) {
      final delay = (chunk.nextAttemptAt ?? 0) - _now().millisecondsSinceEpoch;
      if (delay > 0) {
        wakeIn(Duration(milliseconds: delay));
        continue;
      }
      final error = await _uploadChunk(
        meeting,
        remoteId,
        chunk,
        wakeIn,
        repair: true,
      );
      if (error == null || error.retryable) continue;
      if (error.requiresReconnect || error.statusCode == 402) throw error;
      await store.setAudioRetry(
        meeting.id,
        false,
        error: '$_audioWarning ${error.message}',
      );
      return error.message;
    }
    chunks = await store.chunks(meeting.id);
    if (chunks.any((chunk) => chunk.status == 'pending')) return null;
    final total = _completeChunkCount(chunks);
    if (total == 0) {
      await store.setAudioRetry(meeting.id, false, error: _audioWarning);
      return _audioWarning;
    }
    try {
      await api.finishAudio(remoteId, total);
      await store.setAudioRetry(
        meeting.id,
        true,
        error: _audioWarning,
        submitted: true,
      );
    } on ApiException catch (error) {
      if (error.code != 'meeting_incomplete_chunks') rethrow;
      for (final chunk in chunks.where(
        (chunk) => error.missingSeqs.contains(chunk.seq),
      )) {
        await store.updateChunk(
          meeting.id,
          chunk.seq,
          status: 'pending',
          attempts: 0,
          nextAttemptAt: 0,
        );
      }
    }
    wakeIn(const Duration(seconds: 20));
    return null;
  }

  static const _audioWarning =
      'صدا در صداسنج آماده نیست؛ فایل ضبط را نگه دارید و ارسال صدا را دوباره امتحان کنید. (JN-UPL-0002)';

  Future<String?> _followProcessing(
    Meeting meeting,
    String remoteId,
    void Function(Duration) wakeIn,
  ) async {
    final RemoteStatus remote;
    try {
      remote = await api.status(remoteId);
    } on ApiException catch (e) {
      if (e.statusCode != 404) rethrow;
      // Deleted on the server (e.g. from the panel): stop polling it.
      await store.setStatus(
        meeting.id,
        MeetingStatus.failed,
        error: 'این جلسه در صداسنج پیدا نشد؛ احتمالاً از پنل حذف شده است.',
      );
      return null;
    }
    if (remote.isComplete) {
      if (remote.audioAvailable == true || remote.audioAvailable == null) {
        await _cleanUploadedChunks(meeting.id);
      }
      await store.setStatus(
        meeting.id,
        MeetingStatus.complete,
        error: remote.audioErrorCode != null ? _audioWarning : meeting.error,
      );
      if (remote.audioExpected &&
          remote.audioAvailable == false &&
          remote.audioErrorCode == null) {
        await store.setAudioRetry(meeting.id, true, submitted: true);
        wakeIn(const Duration(seconds: 20));
      }
    } else if (remote.isFailed) {
      await store.setStatus(
        meeting.id,
        MeetingStatus.failed,
        error: workspace == kWorkspacePrimary
            ? 'پردازش جلسه ناموفق بود؛ از منوی همین جلسه دوباره تلاش کنید.'
            : 'پردازش جلسه ناموفق بود؛ در پنل سازمان «تلاش مجدد» را بزنید.',
      );
    } else {
      wakeIn(const Duration(seconds: 20));
    }
    return null;
  }
}
