import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:sqflite/sqflite.dart';

import '../../../core/audio/chunk_writer.dart';
import '../../../core/audio/wav.dart';
import '../../../core/db/app_database.dart';
import '../../../core/speaker/server_diarizer.dart';
import '../../upload/upload_queue.dart';
import 'attendee.dart';
import 'meeting.dart';
import 'transcript_store.dart';

class MeetingRepository implements UploadStore, TranscriptStore {
  MeetingRepository(this._db);

  final AppDatabase _db;

  Future<List<Meeting>> all() async {
    final rows = await _db.db.query('meetings', orderBy: 'created_at DESC');
    return rows.map(Meeting.fromRow).toList();
  }

  Future<Meeting?> byId(String id) async {
    final rows = await _db.db.query(
      'meetings',
      where: 'id = ?',
      whereArgs: [id],
    );
    return rows.isEmpty ? null : Meeting.fromRow(rows.first);
  }

  Future<void> insert(Meeting meeting) =>
      _db.db.insert('meetings', meeting.toRow());

  Future<void> update(Meeting meeting) => _db.db.update(
    'meetings',
    meeting.toRow(),
    where: 'id = ?',
    whereArgs: [meeting.id],
  );

  /// Replaces the attendees of [meetingId] with [attendees].
  Future<void> setAttendees(String meetingId, List<Attendee> attendees) =>
      _db.db.transaction((txn) async {
        await txn.delete(
          'meeting_attendees',
          where: 'meeting_id = ?',
          whereArgs: [meetingId],
        );
        for (final a in attendees) {
          await txn.insert('meeting_attendees', {
            'meeting_id': meetingId,
            'person_id': a.personId,
            'name_snapshot': a.name,
          }, conflictAlgorithm: ConflictAlgorithm.replace);
        }
      });

  @override
  Future<List<Attendee>> attendees(String meetingId) async {
    final rows = await _db.db.query(
      'meeting_attendees',
      where: 'meeting_id = ?',
      whereArgs: [meetingId],
      orderBy: 'name_snapshot COLLATE NOCASE',
    );
    return [
      for (final r in rows)
        Attendee(
          personId: r['person_id'] as String,
          name: r['name_snapshot'] as String,
        ),
    ];
  }

  Future<void> delete(
    Meeting meeting, {
    List<String> extraFiles = const [],
    String? cancelOrigin,
  }) async {
    await _db.db.transaction((txn) async {
      if (cancelOrigin != null) {
        await txn.insert(
          'meeting_send_cancellations',
          {
            'meeting_id': meeting.id,
            'account_id': meeting.accountId,
            'origin': cancelOrigin,
          },
          conflictAlgorithm: ConflictAlgorithm.ignore,
        );
      }
      await txn.delete('meetings', where: 'id = ?', whereArgs: [meeting.id]);
      await txn.delete(
        'settings',
        where: 'key = ?',
        whereArgs: ['${AppDatabase.diarizationTaskKeyPrefix}${meeting.id}'],
      );
    });
    for (final path in [meeting.audioPath, ...extraFiles]) {
      final file = File(path);
      if (await file.exists()) await file.delete();
    }
  }

  /// Resets meetings left mid-pipeline by a killed app to a stable status.
  Future<void> recoverStaleStatuses() async {
    await _db.db.rawUpdate('''
    UPDATE meetings SET status = CASE
      WHEN status = 'transcribing' AND EXISTS(
        SELECT 1 FROM segments WHERE meeting_id = meetings.id
      ) THEN 'transcribed'
      ELSE 'recorded'
    END
    WHERE status = 'transcribing'
  ''');
    // A closed recording can never still be "recording".
    await _db.db.rawUpdate('''
    UPDATE meetings SET status = 'recorded'
    WHERE status = 'recording' AND recording_state = 'finished'
  ''');
  }

  @override
  Future<List<Segment>> segments(String meetingId) async {
    final rows = await _db.db.query(
      'segments',
      where: 'meeting_id = ?',
      whereArgs: [meetingId],
      orderBy: 't_start_ms ASC',
    );
    return rows.map(Segment.fromRow).toList();
  }

  /// Recovery is insert-only: never replace an edit or a concurrent result.
  Future<bool> saveRecoveredTranscript(
    Meeting meeting,
    List<Segment> segments,
    String identity,
  ) => _db.db.transaction((txn) async {
    if (segments.isEmpty) return false;
    final updated = await txn.rawUpdate(
      '''
      UPDATE meetings SET status = 'transcribed', asr_identity = ?
      WHERE id = ? AND account_id = ? AND audio_path = ?
        AND status = 'recorded' AND recording_state = 'finished'
        AND text_revision = 0 AND text_sync_pending = 0
        AND NOT EXISTS (SELECT 1 FROM segments WHERE meeting_id = meetings.id)
    ''',
      [identity, meeting.id, meeting.accountId, meeting.audioPath],
    );
    if (updated != 1) return false;
    final batch = txn.batch();
    for (final segment in segments) {
      batch.insert('segments', {'meeting_id': meeting.id, ...segment.toRow()});
    }
    await batch.commit(noResult: true);
    return true;
  });

  /// First non-empty segment texts in time order, for the list preview.
  Future<String> previewText(String meetingId, {int limit = 4}) async {
    final rows = await _db.db.query(
      'segments',
      columns: ['text'],
      where: "meeting_id = ? AND TRIM(text) != ''",
      whereArgs: [meetingId],
      orderBy: 't_start_ms ASC',
      limit: limit,
    );
    return rows.map((r) => (r['text'] as String).trim()).join(' ');
  }

  /// Ids of meetings whose stored transcript contains [query]. Arabic ی/ک
  /// variants are folded so typing either form finds the same text.
  Future<Set<String>> searchTranscripts(String query) async {
    final q = foldPersianLetters(query.trim());
    if (q.isEmpty) return const {};
    final escaped = q
        .replaceAll(r'\', r'\\')
        .replaceAll('%', r'\%')
        .replaceAll('_', r'\_');
    final rows = await _db.db.rawQuery(
      "SELECT DISTINCT meeting_id FROM segments WHERE "
      "REPLACE(REPLACE(text, 'ي', 'ی'), 'ك', 'ک') LIKE ? ESCAPE '\\'",
      ['%$escaped%'],
    );
    return {for (final r in rows) r['meeting_id']! as String};
  }

  @override
  Future<void> replaceSegments(String meetingId, List<Segment> segments) =>
      _replaceSegments(meetingId, segments, sync: false);

  Future<int> saveEditedSegments(
    String meetingId,
    List<Segment> segments, {
    required bool sync,
  }) => _replaceSegments(meetingId, segments, sync: sync);

  Future<int> _replaceSegments(
    String meetingId,
    List<Segment> segments, {
    required bool sync,
  }) => _db.db.transaction((txn) async {
    final batch = txn.batch();
    batch.delete('segments', where: 'meeting_id = ?', whereArgs: [meetingId]);
    for (final s in segments) {
      batch.insert('segments', {'meeting_id': meetingId, ...s.toRow()});
    }
    if (sync) {
      batch.rawUpdate(
        'UPDATE meetings SET text_revision = text_revision + 1, '
        'text_sync_pending = 1 WHERE id = ?',
        [meetingId],
      );
    }
    await batch.commit(noResult: true);
    if (!sync) return 0;
    final row = await txn.query(
      'meetings',
      columns: ['text_revision'],
      where: 'id = ?',
      whereArgs: [meetingId],
    );
    return row.single['text_revision'] as int;
  });

  /// Records how the stored transcript was produced (ASR parity identity).
  @override
  Future<void> setAsrIdentity(String meetingId, String identity) =>
      _db.db.update(
        'meetings',
        {'asr_identity': identity},
        where: 'id = ?',
        whereArgs: [meetingId],
      );

  /// Adds segments after the ones already stored (live draft written while
  /// the recording is still running), in one transaction.
  @override
  Future<void> appendSegments(String meetingId, List<Segment> segments) async {
    if (segments.isEmpty) return;
    final batch = _db.db.batch();
    for (final s in segments) {
      batch.insert('segments', {'meeting_id': meetingId, ...s.toRow()});
    }
    await batch.commit(noResult: true);
  }

  Future<void> insertChunk(String meetingId, ChunkInfo chunk) =>
      _db.db.insert('upload_chunks', {
        'meeting_id': meetingId,
        'seq': chunk.seq,
        'local_path': chunk.path,
        'bytes': chunk.bytes,
        't_start_ms': chunk.startMs,
        't_end_ms': chunk.endMs,
      }, conflictAlgorithm: ConflictAlgorithm.replace);

  Future<List<Map<String, Object?>>> chunkRows(String meetingId) =>
      _db.db.query(
        'upload_chunks',
        where: 'meeting_id = ?',
        whereArgs: [meetingId],
        orderBy: 'seq ASC',
      );

  /// Finishes meetings whose recording was cut short (crash, kill, battery):
  /// repairs the full WAV and any unclosed chunk file, registers the orphan
  /// chunk for upload and marks the meeting as recorded. Returns how many
  /// meetings were recovered.
  Future<int> recoverInterruptedRecordings(String chunksRoot) async {
    final rows = await _db.db.query(
      'meetings',
      where: "recording_state = 'recording'",
    );
    for (final row in rows) {
      final meeting = Meeting.fromRow(row);
      final fullDuration = await repairWavHeader(meeting.audioPath);
      final registered = {
        for (final c in await chunkRows(meeting.id)) c['local_path'] as String,
      };
      var endMs = 0;
      for (final c in await chunkRows(meeting.id)) {
        endMs = c['t_end_ms'] as int;
      }
      final dir = Directory('$chunksRoot/${meeting.id}');
      if (await dir.exists()) {
        final files = await dir
            .list()
            .where((e) => e is File && e.path.endsWith('.wav'))
            .map((e) => e.path)
            .toList();
        files.sort();
        for (final path in files) {
          if (registered.contains(path)) continue;
          final filename = path.split(Platform.pathSeparator).last;
          final seq = int.tryParse(filename.replaceFirst('.wav', ''));
          if (seq == null) continue;
          final length = await repairWavHeader(path);
          if (length == null || length == Duration.zero) {
            await File(path).delete();
            continue;
          }
          final info = ChunkInfo(
            seq: seq,
            path: path,
            startMs: endMs,
            endMs: endMs + length.inMilliseconds,
            bytes: await File(path).length(),
          );
          await insertChunk(meeting.id, info);
          endMs = info.endMs;
        }
      }
      final duration = fullDuration ?? Duration(milliseconds: endMs);
      await update(
        meeting.copyWith(
          recordingState: 'finished',
          status: duration == Duration.zero
              ? MeetingStatus.failed
              : MeetingStatus.recorded,
          duration: duration,
          error: duration == Duration.zero
              ? 'ضبط پیش از ذخیره قطع شد و صدایی باقی نماند.'
              : null,
        ),
      );
    }
    return rows.length;
  }

  Future<void> recoverUploadAudio(Meeting meeting, Directory directory) async {
    final source = File(meeting.audioPath);
    if (!await source.exists()) return;
    final original = await chunks(meeting.id);
    final info = await readWavInfo(source.path);
    if (info.channels != 1 || info.sampleRate != 16000) return;
    final forming = <UploadChunk>[];
    for (final chunk in original) {
      if (chunk.status != 'sent' && !await File(chunk.path).exists()) {
        forming.add(chunk);
      }
    }
    if (original.isEmpty ||
        (meeting.remoteMeetingId == null &&
            (forming.isNotEmpty ||
                original.last.endMs < info.duration.inMilliseconds ||
                original.asMap().entries.any(
                  (entry) => entry.key != entry.value.seq,
                )))) {
      await directory.create(recursive: true);
      final staging = await directory.createTemp('recovered-');
      final recovered = <ChunkInfo>[];
      final writer = ChunkWriter(
        dir: staging,
        onChunk: recovered.add,
        sampleRate: info.sampleRate,
      );
      try {
        await for (final block in source.openRead(
          info.dataOffset,
          info.dataOffset + info.dataBytes,
        )) {
          await writer.add(
            block is Uint8List ? block : Uint8List.fromList(block),
          );
        }
        await writer.close();
        await _db.db.transaction((txn) async {
          final batch = txn.batch();
          batch.delete(
            'upload_chunks',
            where: 'meeting_id = ?',
            whereArgs: [meeting.id],
          );
          for (final chunk in recovered) {
            batch.insert('upload_chunks', {
              'meeting_id': meeting.id,
              'seq': chunk.seq,
              'local_path': chunk.path,
              'bytes': chunk.bytes,
              't_start_ms': chunk.startMs,
              't_end_ms': chunk.endMs,
            });
          }
          await batch.commit(noResult: true);
        });
      } catch (_) {
        await writer.close().catchError((Object _) {});
        await staging.delete(recursive: true);
        rethrow;
      }
      return;
    }
    for (final chunk in forming) {
      final start = (chunk.startMs * info.sampleRate ~/ 1000).clamp(
        0,
        info.frameCount,
      );
      final end = (chunk.endMs * info.sampleRate ~/ 1000).clamp(
        start,
        info.frameCount,
      );
      if (end <= start) continue;
      final target = File(chunk.path);
      await target.parent.create(recursive: true);
      final temporary = await target.parent.createTemp('repair-');
      try {
        final output = File('${temporary.path}/part.wav');
        final writer = await WavFileWriter.open(
          output,
          sampleRate: info.sampleRate,
          channels: 1,
        );
        try {
          await for (final block in source.openRead(
            info.dataOffset + start * 2,
            info.dataOffset + end * 2,
          )) {
            await writer.add(
              block is Uint8List ? block : Uint8List.fromList(block),
            );
          }
        } finally {
          await writer.close();
        }
        await output.rename(target.path);
        await _db.db.update(
          'upload_chunks',
          {'bytes': await target.length(), 'sha256': null},
          where: 'meeting_id = ? AND seq = ?',
          whereArgs: [meeting.id, chunk.seq],
        );
      } finally {
        await temporary.delete(recursive: true);
      }
    }
  }

  @override
  Future<List<Meeting>> uploadableMeetings({String? accountId}) async {
    final owned = _ownedBy(accountId);
    final rows = await _db.db.query(
      'meetings',
      where:
          "(audio_retry > 0 OR (send_text = 1 AND recording_state = 'finished' "
          "AND speakers_state IN ('done', 'failed', 'skipped') AND status IN "
          "('recorded', 'transcribed', 'uploading', 'processing')))"
          "$owned",
      orderBy: 'created_at ASC',
    );
    return rows.map(Meeting.fromRow).toList();
  }

  /// SQL fragment limiting rows to one account; rows with no account (written
  /// before v15) are left out so they are never sent with the wrong key.
  static String _ownedBy(String? accountId) =>
      accountId == null || accountId.isEmpty
      ? " AND (account_id IS NULL OR account_id = '')"
      : " AND account_id = '${accountId.replaceAll("'", "''")}'";

  /// Tags meetings recorded before accounts were stored with the account that
  /// is signing in now. Called only when the device had no account id yet.
  Future<int> adoptLegacyMeetings(String accountId) => _db.db.update(
    'meetings',
    {'account_id': accountId},
    where: "account_id IS NULL OR account_id = ''",
  );

  /// Meetings on this phone that belong to an earlier account (or predate
  /// account ids). They are never sent with the current account's key.
  Future<List<Meeting>> meetingsOfOtherAccounts(String accountId) async {
    if (accountId.isEmpty) return const [];
    final rows = await _db.db.query(
      'meetings',
      where: "account_id IS NULL OR account_id = '' OR account_id != ?",
      whereArgs: [accountId],
      orderBy: 'created_at ASC',
    );
    return rows.map(Meeting.fromRow).toList();
  }

  /// Remembers that a meeting must also be removed from SedaSanj. Survives a
  /// lost connection, so deleting on the phone always reaches the server.
  Future<void> queueServerDelete(
    String remoteMeetingId, {
    required String accountId,
  }) => _db.db.insert('server_deletes', {
    'remote_meeting_id': remoteMeetingId,
    'account_id': accountId,
    'created_at': DateTime.now().millisecondsSinceEpoch,
  }, conflictAlgorithm: ConflictAlgorithm.ignore);

  @override
  Future<List<String>> pendingServerDeletes({
    int limit = 50,
    String? accountId,
  }) async {
    if (accountId == null || accountId.isEmpty) return [];
    final rows = await _db.db.query(
      'server_deletes',
      where: 'account_id = ?',
      whereArgs: [accountId],
      orderBy: 'created_at ASC',
      limit: limit,
    );
    return [for (final row in rows) row['remote_meeting_id'] as String];
  }

  @override
  Future<void> clearServerDelete(String remoteMeetingId) => _db.db.delete(
    'server_deletes',
    where: 'remote_meeting_id = ?',
    whereArgs: [remoteMeetingId],
  );

  /// Chooses where one meeting goes; only allowed before it was sent, because a
  /// meeting already started on the server belongs to that workspace's key.
  Future<void> setWorkspace(String id, String workspace) => _db.db.update(
    'meetings',
    {'workspace': workspace},
    where: 'id = ? AND remote_meeting_id IS NULL',
    whereArgs: [id],
  );

  /// Moves meetings that are not fully sent yet to [workspace] (used when the
  /// organization link is removed, so nothing is left waiting for a key that is gone).
  /// [from] limits the move to one previous workspace.
  Future<void> moveUnsentToWorkspace(
    String workspace, {
    String? from,
    String? accountId,
  }) => _db.db.update(
    'meetings',
    {'workspace': workspace},
    where:
        "status IN ('recording', 'recorded', 'transcribed') "
        'AND remote_meeting_id IS NULL AND workspace != ?'
        '${from == null ? '' : ' AND workspace = ?'}'
        '${accountId == null ? '' : " AND account_id = ?"}',
    whereArgs: [
      workspace,
      if (from != null) from,
      if (accountId != null) accountId,
    ],
  );

  /// Re-tags the meetings of one connection with the account that signs in
  /// after it (organization-only mode → personal account).
  Future<int> reassignAccountId({required String from, required String to}) =>
      _db.db.update(
        'meetings',
        {'account_id': to},
        where: 'account_id = ?',
        whereArgs: [from],
      );

  /// Recordings whose people still have to be identified (also those a
  /// closed app left mid-analysis).
  Future<List<Meeting>> speakerAnalysisPending() async {
    final rows = await _db.db.query(
      'meetings',
      where:
          "speakers_state IN ('pending', 'analyzing') AND recording_state = 'finished' "
          "AND status != 'recording'",
      orderBy: 'created_at ASC',
    );
    return rows.map(Meeting.fromRow).toList();
  }

  /// Resolve only pending rows. A timing change cannot turn an unlabelled
  /// transcript into a successful speaker analysis.
  Future<void> settleLiveSpeakers(String id) => _db.db.rawUpdate(
    """
    UPDATE meetings SET speakers_state = CASE WHEN EXISTS (
      SELECT 1 FROM segments WHERE meeting_id = meetings.id AND COALESCE(speaker, '') != ''
    ) THEN 'done' ELSE 'skipped' END
    WHERE id = ? AND speakers_state IN ('pending', 'analyzing')
  """,
    [id],
  );

  Future<void> setSpeakersState(String id, String state) => _db.db.update(
    'meetings',
    {'speakers_state': state},
    where: 'id = ?',
    whereArgs: [id],
  );

  /// The server diarization task this meeting is waiting for, if one was
  /// stored before the app closed. Polling it again continues the analysis
  /// instead of sending the audio a second time.
  Future<SavedDiarizationTask?> diarizationTask(String meetingId) async {
    final raw = await _db.getSetting(
      '${AppDatabase.diarizationTaskKeyPrefix}$meetingId',
    );
    return raw == null ? null : SavedDiarizationTask.fromJson(raw);
  }

  Future<void> saveDiarizationTask(
    String meetingId,
    SavedDiarizationTask task,
  ) => _db.setSetting(
    '${AppDatabase.diarizationTaskKeyPrefix}$meetingId',
    jsonEncode(task.toJson()),
  );

  Future<void> clearDiarizationTask(String meetingId) =>
      _db.deleteSetting('${AppDatabase.diarizationTaskKeyPrefix}$meetingId');

  /// What still has to leave the phone: unsent audio chunks of meetings the
  /// queue will send, and transcript edits not yet pushed. The self-updater
  /// installs only when both are zero.
  Future<({int pendingChunks, int textSyncPending})> updateBacklog() async {
    final chunks = await _db.db.rawQuery(
      "SELECT COUNT(*) AS n FROM upload_chunks c JOIN meetings m ON m.id = c.meeting_id "
      "WHERE c.status != 'sent' AND m.send_text = 1 AND m.status IN "
      "('recording', 'recorded', 'transcribed', 'uploading', 'processing')",
    );
    final text = await _db.db.rawQuery(
      'SELECT COUNT(*) AS n FROM meetings WHERE text_sync_pending = 1',
    );
    return (
      pendingChunks: (chunks.first['n'] as int?) ?? 0,
      textSyncPending: (text.first['n'] as int?) ?? 0,
    );
  }

  @override
  Future<List<UploadChunk>> chunks(String meetingId) async {
    final rows = await chunkRows(meetingId);
    return [
      for (final r in rows)
        UploadChunk(
          seq: r['seq'] as int,
          path: r['local_path'] as String,
          startMs: r['t_start_ms'] as int,
          endMs: r['t_end_ms'] as int,
          status: r['status'] as String,
          attempts: r['attempts'] as int,
          sha256: r['sha256'] as String?,
          nextAttemptAt: r['next_attempt_at'] as int?,
          deviceText: r['device_text'] as String?,
        ),
    ];
  }

  @override
  Future<void> updateChunk(
    String meetingId,
    int seq, {
    String? status,
    int? attempts,
    int? nextAttemptAt,
    String? lastError,
    String? sha256,
  }) => _db.db.update(
    'upload_chunks',
    {
      'status': ?status,
      'attempts': ?attempts,
      'next_attempt_at': ?nextAttemptAt,
      'last_error_code': ?lastError,
      'sha256': ?sha256,
    },
    where: 'meeting_id = ? AND seq = ?',
    whereArgs: [meetingId, seq],
  );

  /// Queues the meeting's transcript for (re)sending, e.g. from the detail
  /// screen after the switch was off or a send failed for good.
  Future<bool> updateUnsentOutput(
    String id,
    String code,
    Map<String, String> values,
  ) async =>
      await _db.db.update(
        'meetings',
        {
          'output_type_code': code,
          'output_type_input_values': jsonEncode(values),
        },
        where: "id = ? AND remote_meeting_id IS NULL AND status = 'failed'",
        whereArgs: [id],
      ) ==
      1;

  Future<int> requestSend(
    String id, {
    required String workspace,
    required String accountId,
    required String destination,
    required String origin,
  }) => _db.db.rawUpdate(
    '''
    UPDATE meetings SET send_text = 1, error = NULL,
      workspace = ?, destination = ?, send_origin = ?, status = 'recorded'
    WHERE id = ? AND account_id = ? AND status IN ('recorded', 'transcribed', 'failed')
      AND speakers_state IN ('done', 'failed', 'skipped')
      AND (remote_meeting_id IS NULL OR
        (workspace = ? AND (destination IS ? OR (workspace = 'primary' AND destination IS NULL))))
  ''',
    [workspace, destination, origin, id, accountId, workspace, destination],
  );

  Future<List<String>> pendingSendCancellations(
    String accountId,
    String origin,
  ) async {
    final rows = await _db.db.query(
      'meeting_send_cancellations',
      where: 'account_id = ? AND origin = ?',
      whereArgs: [accountId, origin],
      limit: 20,
    );
    return [for (final row in rows) row['meeting_id'] as String];
  }

  Future<void> clearSendCancellation(String id) => _db.db.delete(
    'meeting_send_cancellations',
    where: 'meeting_id = ?',
    whereArgs: [id],
  );

  /// Turns sending back on for meetings that were recorded while the switch
  /// was off (or before SedaSanj was connected) and have text but were never
  /// sent. Called when the app connects and when the switch is turned on.
  Future<int> enableSendForUnsent({String? accountId}) {
    final owned = _ownedBy(accountId);
    return _db.db.rawUpdate('''
    UPDATE meetings SET send_text = 1
    WHERE send_text = 0 AND remote_meeting_id IS NULL
      AND status IN ('recorded', 'transcribed')
      $owned
      AND EXISTS (
        SELECT 1 FROM segments s
        WHERE s.meeting_id = meetings.id AND TRIM(s.text) != ''
      )
  ''');
  }

  @override
  Future<List<Meeting>> textSyncPendingMeetings() async {
    final rows = await _db.db.query(
      'meetings',
      where:
          "text_sync_pending = 1 AND remote_meeting_id IS NOT NULL AND "
          "status IN ('processing', 'uploaded', 'complete')",
      orderBy: 'created_at ASC',
    );
    return rows.map(Meeting.fromRow).toList();
  }

  /// Marks whether an edit of an already sent text still has to reach SedaSanj.
  @override
  Future<void> setTextSyncPending(String id, bool pending, {int? revision}) =>
      _db.db.update(
        'meetings',
        {'text_sync_pending': pending ? 1 : 0},
        where: revision == null ? 'id = ?' : 'id = ? AND text_revision = ?',
        whereArgs: [id, ?revision],
      );

  @override
  Future<void> setSendText(String id, bool send) => _db.db.update(
    'meetings',
    {'send_text': send ? 1 : 0},
    where: 'id = ?',
    whereArgs: [id],
  );

  @override
  Future<Meeting?> meeting(String id) => byId(id);

  @override
  Future<void> setAudioRetry(
    String id,
    bool pending, {
    String? error,
    bool submitted = false,
  }) async {
    await _db.db.update(
      'meetings',
      {'audio_retry': pending ? (submitted ? 2 : 1) : 0, 'error': error},
      where: 'id = ?',
      whereArgs: [id],
    );
  }

  Future<void> requestAudioRetry(String meetingId) =>
      _db.db.transaction((txn) async {
        await txn.update(
          'upload_chunks',
          {'status': 'pending', 'attempts': 0, 'next_attempt_at': 0},
          where: 'meeting_id = ? AND status = ?',
          whereArgs: [meetingId, 'failed'],
        );
        await txn.update(
          'meetings',
          {'audio_retry': 1},
          where: 'id = ?',
          whereArgs: [meetingId],
        );
      });

  @override
  Future<bool> claimUpload(
    Meeting meeting, {
    String? destination,
    String? origin,
  }) async =>
      await _db.db.rawUpdate(
        "UPDATE meetings SET status = 'uploading', destination = coalesce(destination, ?), "
        "send_origin = coalesce(send_origin, ?) "
        "WHERE id = ? AND send_text = 1 AND workspace = ? AND account_id = ? "
        "AND destination IS ? AND speakers_state IN ('done', 'failed', 'skipped') "
        "AND status IN ('recorded', 'transcribed', 'uploading')",
        [
          destination,
          origin,
          meeting.id,
          meeting.workspace,
          meeting.accountId,
          meeting.destination,
        ],
      ) ==
      1;

  @override
  Future<void> setRemoteMeetingId(String id, String remoteId) => _db.db.update(
    'meetings',
    {'remote_meeting_id': remoteId},
    where: 'id = ?',
    whereArgs: [id],
  );

  @override
  Future<void> setStatus(String id, MeetingStatus status, {String? error}) =>
      _db.db.update(
        'meetings',
        {'status': status.name, 'error': error},
        where: 'id = ?',
        whereArgs: [id],
      );

  /// Closes the recording on the meeting row without touching the columns the
  /// upload queue writes concurrently (remote id, status while uploading).
  Future<void> finishRecording(String id, Duration duration) =>
      _db.db.rawUpdate(
        '''
    UPDATE meetings SET recording_state = 'finished', duration_ms = ?,
      status = CASE WHEN status = 'recording' THEN 'recorded' ELSE status END
    WHERE id = ?
  ''',
        [duration.inMilliseconds, id],
      );

  /// (sent, total) chunk counts for upload progress.
  Future<(int, int)> chunkCounts(String meetingId) async {
    final rows = await chunkRows(meetingId);
    final sent = rows.where((r) => r['status'] == 'sent').length;
    return (sent, rows.length);
  }
}

/// Folds Arabic yeh/kaf to their Persian forms for text matching.
String foldPersianLetters(String s) =>
    s.replaceAll('ي', 'ی').replaceAll('ك', 'ک');
