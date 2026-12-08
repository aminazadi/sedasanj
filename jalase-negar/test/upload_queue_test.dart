import 'dart:async';
import 'dart:io';
import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/platform/api_client.dart';
import 'package:jalase_negar/features/meetings/data/attendee.dart';
import 'package:jalase_negar/features/meetings/data/meeting.dart';
import 'package:jalase_negar/features/upload/upload_queue.dart';

class FakeStore implements UploadStore {
  FakeStore(this.meetings, this.segmentMap, [Map<String, List<UploadChunk>>? c])
    : chunkMap = c ?? {};

  final List<Meeting> meetings;
  final Map<String, List<Segment>> segmentMap;
  final Map<String, List<UploadChunk>> chunkMap;
  final List<String> serverDeletes = [];

  @override
  Future<List<Meeting>> uploadableMeetings({String? accountId}) async => [
    for (final m in meetings)
      if ((accountId == null ||
              accountId.isEmpty ||
              m.accountId == accountId) &&
          (m.audioRetry ||
              (m.sendText &&
                  const [
                    MeetingStatus.recording,
                    MeetingStatus.recorded,
                    MeetingStatus.transcribed,
                    MeetingStatus.uploading,
                    MeetingStatus.processing,
                  ].contains(m.status))))
        m,
  ];

  @override
  Future<List<String>> pendingServerDeletes({
    int limit = 50,
    String? accountId,
  }) async => serverDeletes.take(limit).toList();

  @override
  Future<void> clearServerDelete(String remoteMeetingId) async =>
      serverDeletes.remove(remoteMeetingId);

  @override
  Future<List<UploadChunk>> chunks(String id) async => chunkMap[id] ?? [];

  @override
  Future<void> updateChunk(
    String meetingId,
    int seq, {
    String? status,
    int? attempts,
    int? nextAttemptAt,
    String? lastError,
    String? sha256,
  }) async {
    final list = chunkMap[meetingId]!;
    final i = list.indexWhere((c) => c.seq == seq);
    final c = list[i];
    list[i] = UploadChunk(
      seq: c.seq,
      path: c.path,
      startMs: c.startMs,
      endMs: c.endMs,
      status: status ?? c.status,
      attempts: attempts ?? c.attempts,
      sha256: sha256 ?? c.sha256,
      nextAttemptAt: nextAttemptAt ?? c.nextAttemptAt,
    );
  }

  @override
  Future<List<Segment>> segments(String id) async => segmentMap[id] ?? [];

  final Map<String, List<Attendee>> attendeeMap = {};

  @override
  Future<List<Attendee>> attendees(String meetingId) async =>
      attendeeMap[meetingId] ?? const [];

  @override
  Future<Meeting?> meeting(String id) async =>
      meetings.where((m) => m.id == id).firstOrNull;

  @override
  Future<bool> claimUpload(
    Meeting meeting, {
    String? destination,
    String? origin,
  }) async {
    await setStatus(meeting.id, MeetingStatus.uploading);
    return true;
  }

  @override
  Future<void> setRemoteMeetingId(String id, String remoteId) async {
    final i = meetings.indexWhere((m) => m.id == id);
    meetings[i] = meetings[i].copyWith(remoteMeetingId: remoteId);
  }

  @override
  Future<void> setStatus(
    String id,
    MeetingStatus status, {
    String? error,
  }) async {
    final i = meetings.indexWhere((m) => m.id == id);
    meetings[i] = meetings[i].copyWith(status: status, error: error);
  }

  @override
  Future<void> setAudioRetry(
    String id,
    bool pending, {
    String? error,
    bool submitted = false,
  }) async {
    final i = meetings.indexWhere((m) => m.id == id);
    meetings[i] = meetings[i].copyWith(
      audioRetry: pending,
      audioRetrySubmitted: submitted,
      error: error,
    );
  }

  @override
  Future<void> setSendText(String id, bool send) async {
    final i = meetings.indexWhere((m) => m.id == id);
    meetings[i] = meetings[i].copyWith(sendText: send);
  }

  @override
  Future<List<Meeting>> textSyncPendingMeetings() async => [
    for (final m in meetings)
      if (m.textSyncPending && m.remoteMeetingId != null) m,
  ];

  @override
  Future<void> setTextSyncPending(
    String id,
    bool pending, {
    int? revision,
  }) async {
    final i = meetings.indexWhere((m) => m.id == id);
    if (revision == null || meetings[i].textRevision == revision) {
      meetings[i] = meetings[i].copyWith(textSyncPending: pending);
    }
  }
}

class FakeApi implements MeetingUploadApi {
  int createCalls = 0;

  /// A category the server no longer has published; its session is refused.
  String? unpublishedType;
  List<Attendee> lastAttendees = const [];
  String lastOutputType = kBuiltinOutputType;
  Map<String, String> lastOutputTypeInputValues = const {};
  int transcriptCalls = 0;
  int finishCalls = 0;
  final List<int> chunkSeqs = [];
  ApiException? chunkError;
  String sessionKind = 'text';
  String remoteStatus = 'processing';
  String? remoteErrorCode;
  bool? remoteAudioAvailable;
  bool remoteAudioExpected = false;
  final List<String> resumed = [];
  List<int> resumableSeqs = const [];
  ApiException? transcriptError;
  Future<void>? waitForTranscript;
  ApiException? finishError;
  List<Segment>? sentSegments;
  String? sentIdentity;
  int? finishedChunks;
  final List<String> cancelled = [];
  final List<String> deleted = [];

  @override
  Future<void> cancel(String meetingId) async => cancelled.add(meetingId);

  @override
  Future<void> finishAudio(String meetingId, int totalChunks) async {}

  @override
  Future<void> deleteMeeting(String meetingId) async => deleted.add(meetingId);

  @override
  Future<RemoteSession> createSession({
    required String clientMeetingId,
    required String title,
    required DateTime startedAt,
    required String appVersion,
    List<Attendee> attendees = const [],
    String outputType = kBuiltinOutputType,
    Map<String, String> outputTypeInputValues = const {},
  }) async {
    createCalls += 1;
    if (unpublishedType != null && outputType == unpublishedType) {
      throw const ApiException(
        message: 'این دسته وجود ندارد یا منتشر نشده است.',
        code: 'output_type_not_found',
        statusCode: 404,
      );
    }
    lastAttendees = attendees;
    lastOutputType = outputType;
    lastOutputTypeInputValues = outputTypeInputValues;
    return RemoteSession(
      meetingId: 'remote-1',
      status: 'receiving',
      receivedSeqs: const [],
      inputKind: sessionKind,
    );
  }

  @override
  Future<void> putChunk({
    required String meetingId,
    required int seq,
    required String filePath,
    required int startMs,
    required int endMs,
    required String sha256,
    String? deviceText,
    bool repair = false,
  }) async {
    if (chunkError != null) throw chunkError!;
    chunkSeqs.add(seq);
  }

  @override
  Future<void> putTranscript({
    required String meetingId,
    required List<Segment> segments,
    String? asrIdentity,
  }) async {
    transcriptCalls += 1;
    await waitForTranscript;
    if (transcriptError != null) throw transcriptError!;
    sentSegments = segments;
    sentIdentity = asrIdentity;
  }

  @override
  Future<RemoteStatus> status(String meetingId) async => RemoteStatus(
    status: remoteStatus,
    receivedSeqs: const [],
    progressPct: 50,
    errorCode: remoteErrorCode,
    audioAvailable: remoteAudioAvailable,
    audioExpected: remoteAudioExpected,
  );

  @override
  Future<RemoteSession> resumeUpload(String meetingId) async {
    resumed.add(meetingId);
    return RemoteSession(
      meetingId: meetingId,
      status: 'receiving',
      receivedSeqs: resumableSeqs,
      inputKind: 'text',
    );
  }

  @override
  Future<void> finish({
    required String meetingId,
    required DateTime endedAt,
    required int totalChunks,
    required int durationMs,
  }) async {
    finishCalls += 1;
    if (finishError != null) throw finishError!;
    finishedChunks = totalChunks;
  }
}

void main() {
  late FakeApi api;
  late FakeStore store;

  Meeting meeting({
    MeetingStatus status = MeetingStatus.recorded,
    bool sendText = true,
    String? identity = 'live-model',
    String? remoteId,
    String outputTypeCode = kBuiltinOutputType,
    Map<String, String> outputTypeInputValues = const {},
    String accountId = '',
    String workspace = kWorkspacePrimary,
    String? destination,
  }) => Meeting(
    id: 'm1',
    title: 'جلسه',
    createdAt: DateTime(2026, 11, 1, 11),
    duration: const Duration(minutes: 2),
    audioPath: '/nowhere/full.wav',
    sampleRate: 16000,
    channels: 1,
    status: status,
    sendText: sendText,
    asrIdentity: identity,
    remoteMeetingId: remoteId,
    outputTypeCode: outputTypeCode,
    outputTypeInputValues: outputTypeInputValues,
    accountId: accountId,
    workspace: workspace,
    destination: destination,
  );

  const lines = [
    Segment(channel: 0, startMs: 0, endMs: 1000, text: 'سلام'),
    Segment(channel: 0, startMs: 1000, endMs: 2000, text: '   '),
    Segment(channel: 0, startMs: 2000, endMs: 3000, text: 'شروع کنیم'),
  ];

  UploadQueue queue() => UploadQueue(store: store, api: api, random: Random(1));

  late Directory dir;

  setUp(() => dir = Directory.systemTemp.createTempSync('uq'));
  tearDown(() => dir.deleteSync(recursive: true));

  List<UploadChunk> makeChunks(int n) => [
    for (var i = 0; i < n; i++)
      () {
        final f = File('${dir.path}/$i.wav')..writeAsBytesSync([1, 2, 3, i]);
        return UploadChunk(
          seq: i,
          path: f.path,
          startMs: i * 1000,
          endMs: (i + 1) * 1000,
          status: 'pending',
          attempts: 0,
        );
      }(),
  ];

  void setUpStore(Meeting m, [List<Segment> segments = lines, int chunks = 0]) {
    api = FakeApi();
    store = FakeStore([m], {'m1': segments}, {'m1': makeChunks(chunks)});
  }

  test(
    'an unsent organization meeting is bound to the confirmed destination',
    () async {
      final record = meeting(
        workspace: kWorkspaceOrg,
        accountId: 'personal',
        destination: 'org-a',
      );
      final store = FakeStore([record], {record.id: lines});
      final wrong = FakeApi();
      await UploadQueue(
        store: store,
        api: wrong,
        workspace: kWorkspaceOrg,
        accountId: 'personal',
        destination: 'org-b',
      ).processOnce();
      expect(wrong.createCalls, 0);
      final original = FakeApi();
      await UploadQueue(
        store: store,
        api: original,
        workspace: kWorkspaceOrg,
        accountId: 'personal',
        destination: 'org-a',
      ).processOnce();
      expect(original.createCalls, 1);
    },
  );

  test(
    'sends the text only when there is no audio, finishing with zero chunks',
    () async {
      setUpStore(meeting());
      final outcome = await queue().processOnce();
      expect(api.createCalls, 1);
      expect(api.transcriptCalls, 1);
      expect(api.sentSegments!.map((s) => s.text), ['سلام', 'شروع کنیم']);
      expect(api.sentIdentity, 'live-model');
      expect(api.finishCalls, 1);
      expect(api.finishedChunks, 0);
      expect(store.meetings.single.status, MeetingStatus.processing);
      expect(store.meetings.single.remoteMeetingId, 'remote-1');
      expect(outcome.nextWake, isNotNull);
    },
  );

  test('a queued server deletion is sent before meetings', () async {
    setUpStore(meeting());
    store.serverDeletes.add('remote-old');
    await queue().processOnce();
    expect(api.deleted, ['remote-old']);
    expect(store.serverDeletes, isEmpty);
  });

  test(
    'an organization queue leaves personal server deletions alone',
    () async {
      setUpStore(meeting());
      store.serverDeletes.add('remote-old');
      final org = UploadQueue(
        store: store,
        api: api,
        random: Random(1),
        workspace: kWorkspaceOrg,
      );
      await org.processOnce();
      expect(api.deleted, isEmpty);
      expect(store.serverDeletes, ['remote-old']);
    },
  );

  test('a meeting of another account is never sent', () async {
    setUpStore(meeting(accountId: 'account-a'));
    final other = UploadQueue(
      store: store,
      api: api,
      random: Random(1),
      accountId: 'account-b',
    );
    await other.processOnce();
    expect(api.createCalls, 0);
  });

  test('a recording with no text cancels its open server session', () async {
    setUpStore(meeting(remoteId: 'remote-9'), const []);
    await queue().processOnce();
    expect(api.cancelled, ['remote-9']);
    expect(store.meetings.single.sendText, isFalse);
  });

  test(
    'sends the text and the audio chunks, then finishes with their count',
    () async {
      setUpStore(meeting(), lines, 3);
      await queue().processOnce();
      expect(api.transcriptCalls, 1);
      expect(api.chunkSeqs..sort(), [0, 1, 2]);
      expect(api.finishedChunks, 3);
      expect(store.meetings.single.status, MeetingStatus.processing);
      expect(
        File('${dir.path}/0.wav').existsSync(),
        isTrue,
        reason: 'chunk copies remain until assembled audio is confirmed',
      );
    },
  );

  test('audio uploads while recording, the text waits for the end', () async {
    setUpStore(meeting(status: MeetingStatus.recording), const [], 2);
    store.meetings[0] = Meeting(
      id: 'm1',
      title: 'جلسه',
      createdAt: DateTime(2026, 11, 1, 11),
      duration: Duration.zero,
      audioPath: '/nowhere/full.wav',
      sampleRate: 16000,
      channels: 1,
      status: MeetingStatus.recording,
      recordingState: 'recording',
    );
    await queue().processOnce();
    expect(api.chunkSeqs..sort(), [0, 1]);
    expect(api.transcriptCalls, 0);
    expect(api.finishCalls, 0);
  });

  test('an audio chunk the server refuses never blocks the text', () async {
    setUpStore(meeting(), lines, 2);
    api.chunkError = const ApiException(
      message: 'فرمت',
      code: 'meeting_chunk_invalid_audio',
      statusCode: 422,
    );
    await queue().processOnce();
    expect(api.finishedChunks, 0);
    expect(store.meetings.single.status, MeetingStatus.processing);
  });

  test('the chosen attendees go with the new session', () async {
    setUpStore(meeting());
    store.attendeeMap['m1'] = const [Attendee(personId: 'p1', name: 'علی')];
    await queue().processOnce();
    expect(api.lastAttendees, const [Attendee(personId: 'p1', name: 'علی')]);
  });

  test('a meeting left on the default type sends the builtin code', () async {
    setUpStore(meeting());
    await queue().processOnce();
    expect(api.lastOutputType, kBuiltinOutputType);
    expect(api.lastOutputTypeInputValues, const <String, String>{});
  });

  test('the chosen meeting type goes with the new session', () async {
    setUpStore(
      meeting(
        outputTypeCode: 'counseling',
        outputTypeInputValues: const {'client': 'شرکت نمونه'},
      ),
    );
    await queue().processOnce();
    expect(api.lastOutputType, 'counseling');
    expect(api.lastOutputTypeInputValues, const {'client': 'شرکت نمونه'});
  });

  test(
    'an unpublished category requires the user to select another type',
    () async {
      setUpStore(meeting(outputTypeCode: 'counseling'));
      api.unpublishedType = 'counseling';
      await queue().processOnce();
      expect(api.createCalls, 1);
      expect(api.transcriptCalls, 0);
      expect(store.meetings.single.status, MeetingStatus.failed);
      expect(store.meetings.single.error, contains('JN-UPL-0003'));
    },
  );

  test('a meeting with the switch off is never touched', () async {
    setUpStore(meeting(sendText: false));
    await queue().processOnce();
    expect(api.createCalls, 0);
    expect(api.transcriptCalls, 0);
  });

  test(
    'no transcript: nothing is sent and the user gets a next step',
    () async {
      setUpStore(meeting(), const []);
      final outcome = await queue().processOnce();
      expect(api.createCalls, 0);
      expect(store.meetings.single.sendText, isFalse);
      expect(outcome.lastError, contains('رونویسی زنده'));
    },
  );

  test(
    'transcript without an ASR identity counts as not transcribed',
    () async {
      setUpStore(meeting(identity: null));
      await queue().processOnce();
      expect(api.createCalls, 0);
      expect(store.meetings.single.sendText, isFalse);
    },
  );

  test('a session an old app opened as audio is not reused', () async {
    setUpStore(meeting());
    api.sessionKind = 'audio';
    await queue().processOnce();
    expect(api.transcriptCalls, 0);
    expect(store.meetings.single.status, MeetingStatus.failed);
    expect(store.meetings.single.error, contains('نسخه‌ی قدیمی'));
  });

  test('a network error keeps the meeting for the next pass', () async {
    setUpStore(meeting());
    api.transcriptError = const ApiException(message: 'قطع');
    final outcome = await queue().processOnce();
    expect(store.meetings.single.status, MeetingStatus.uploading);
    expect(outcome.nextWake, isNotNull);
    api.transcriptError = null;
    await queue().processOnce();
    expect(api.createCalls, 1, reason: 'the remote id is reused');
    expect(store.meetings.single.status, MeetingStatus.processing);
  });

  test('a refusal is final: the meeting fails instead of looping', () async {
    setUpStore(meeting());
    api.transcriptError = const ApiException(
      message: 'متن نامعتبر',
      code: 'meeting_transcript_invalid',
      statusCode: 422,
    );
    await queue().processOnce();
    expect(store.meetings.single.status, MeetingStatus.failed);
    expect(store.meetings.single.error, 'متن نامعتبر');
  });

  test('a finish the server already holds counts as done', () async {
    setUpStore(meeting());
    api.finishError = const ApiException(
      message: 'بسته',
      code: 'meeting_closed',
      statusCode: 409,
    );
    await queue().processOnce();
    expect(store.meetings.single.status, MeetingStatus.processing);
  });

  test(
    'an expired upload resumes in place and reconciles missing chunks',
    () async {
      setUpStore(meeting(remoteId: 'original'), lines, 3);
      await store.updateChunk('m1', 0, status: 'sent');
      await store.updateChunk('m1', 1, status: 'sent');
      api.remoteStatus = 'canceled';
      api.remoteErrorCode = 'ingest_abandoned';
      api.resumableSeqs = [0];
      api.transcriptError = const ApiException(
        message: 'بسته',
        code: 'meeting_closed',
        statusCode: 409,
      );
      final outcome = await queue().processOnce();
      expect(api.resumed, ['original']);
      expect(api.createCalls, 0);
      expect(outcome.nextWake, const Duration(seconds: 1));
      expect((await store.chunks('m1')).map((chunk) => chunk.status), [
        'sent',
        'pending',
        'pending',
      ]);
      expect(File('${dir.path}/1.wav').existsSync(), isTrue);
      api.transcriptError = null;
      await queue().processOnce();
      expect(api.chunkSeqs, [1, 2]);
      expect(api.finishedChunks, 3);
    },
  );

  test('an explicitly canceled upload preserves its local audio', () async {
    setUpStore(meeting(remoteId: 'original'), lines, 1);
    api.remoteStatus = 'canceled';
    api.chunkError = const ApiException(
      message: 'بسته',
      code: 'meeting_closed',
      statusCode: 409,
    );
    await queue().processOnce();
    expect(api.resumed, isEmpty);
    expect(api.finishCalls, 0);
    expect(store.meetings.single.status, MeetingStatus.failed);
    expect(File('${dir.path}/0.wav').existsSync(), isTrue);
  });

  test(
    'a transcript the server already closed is followed, not failed',
    () async {
      setUpStore(meeting());
      api.transcriptError = const ApiException(
        message: 'بسته',
        code: 'meeting_closed',
        statusCode: 409,
      );
      await queue().processOnce();
      expect(store.meetings.single.status, MeetingStatus.processing);
    },
  );

  test('revoked token stops the pass and asks to reconnect', () async {
    setUpStore(meeting());
    api.transcriptError = const ApiException(
      message: 'توکن',
      statusCode: 401,
      requiresReconnect: true,
    );
    final outcome = await queue().processOnce();
    expect(outcome.needsReconnect, isTrue);
  });

  test('exhausted credit is reported without failing the meeting', () async {
    setUpStore(meeting());
    api.transcriptError = const ApiException(
      message: 'اعتبار',
      statusCode: 402,
    );
    final outcome = await queue().processOnce();
    expect(outcome.creditExhausted, isTrue);
    expect(store.meetings.single.status, MeetingStatus.uploading);
  });

  test(
    'full cloud storage preserves the audio and schedules another upload',
    () async {
      setUpStore(meeting(), lines, 2);
      api.chunkError = const ApiException(
        message: 'فضای ابری پر است',
        code: 'storage_quota_exceeded',
        statusCode: 402,
      );
      final outcome = await queue().processOnce();
      expect(outcome.creditExhausted, isFalse);
      expect(outcome.nextWake, const Duration(minutes: 15));
      expect(api.finishCalls, 0);
      for (final chunk in await store.chunks('m1')) {
        expect(chunk.status, 'pending');
        expect(await File(chunk.path).exists(), isTrue);
      }
    },
  );

  test('processing meetings follow the server until complete', () async {
    setUpStore(meeting(status: MeetingStatus.processing, remoteId: 'remote-1'));
    var outcome = await queue().processOnce();
    expect(store.meetings.single.status, MeetingStatus.processing);
    expect(outcome.nextWake, const Duration(seconds: 20));
    api.remoteStatus = 'complete';
    await queue().processOnce();
    expect(store.meetings.single.status, MeetingStatus.complete);
    expect(api.transcriptCalls, 0);
  });

  test(
    'minutes finish even when verified audio is still being assembled',
    () async {
      setUpStore(
        meeting(status: MeetingStatus.processing, remoteId: 'original'),
        lines,
        1,
      );
      await store.updateChunk('m1', 0, status: 'sent');
      api.remoteStatus = 'complete';
      api.remoteAudioExpected = true;
      api.remoteAudioAvailable = false;
      final outcome = await queue().processOnce();
      expect(store.meetings.single.status, MeetingStatus.complete);
      expect(store.meetings.single.audioRetrySubmitted, isTrue);
      expect(outcome.nextWake, const Duration(seconds: 20));
      expect(File('${dir.path}/0.wav').existsSync(), isTrue);

      api.remoteAudioAvailable = true;
      await queue().processOnce();
      expect(store.meetings.single.audioRetry, isFalse);
      expect(File('${dir.path}/0.wav').existsSync(), isFalse);
    },
  );

  test('a failed server run marks the meeting failed', () async {
    setUpStore(meeting(status: MeetingStatus.processing, remoteId: 'remote-1'));
    api.remoteStatus = 'failed_terminal';
    await queue().processOnce();
    expect(store.meetings.single.status, MeetingStatus.failed);
  });

  group('edited text that has not reached SedaSanj', () {
    Meeting pending() => meeting(
      status: MeetingStatus.complete,
      remoteId: 'remote-1',
    ).copyWith(textSyncPending: true);

    test('is sent again by the next pass without any user action', () async {
      setUpStore(pending());
      final outcome = await queue().processOnce();
      expect(api.transcriptCalls, 1);
      expect(api.sentSegments, hasLength(2));
      expect(store.meetings.single.textSyncPending, isFalse);
      // The server rebuilds the minutes; the queue follows them again.
      expect(store.meetings.single.status, MeetingStatus.processing);
      expect(outcome.nextWake, isNotNull);
    });

    test('stays pending and retries later when the network fails', () async {
      setUpStore(pending());
      api.transcriptError = const ApiException(message: 'قطع');
      final outcome = await queue().processOnce();
      expect(store.meetings.single.textSyncPending, isTrue);
      expect(store.meetings.single.status, MeetingStatus.complete);
      expect(outcome.nextWake, isNotNull);
      api.transcriptError = null;
      await queue().processOnce();
      expect(store.meetings.single.textSyncPending, isFalse);
    });

    test('a refusal for good keeps the manual retry available', () async {
      setUpStore(pending());
      api.transcriptError = const ApiException(
        message: 'نامعتبر',
        statusCode: 422,
      );
      final outcome = await queue().processOnce();
      expect(store.meetings.single.textSyncPending, isTrue);
      expect(outcome.nextWake, isNull);
      expect(outcome.lastError, 'نامعتبر');
    });

    test('a revoked token asks to reconnect', () async {
      setUpStore(pending());
      api.transcriptError = const ApiException(
        message: 'توکن',
        statusCode: 401,
        requiresReconnect: true,
      );
      expect((await queue().processOnce()).needsReconnect, isTrue);
    });
  });

  test(
    'the older edit cannot acknowledge a new edit or overlap its send',
    () async {
      final first = Meeting.fromRow({
        ...meeting(
          status: MeetingStatus.complete,
          remoteId: 'original',
        ).toRow(),
        'text_sync_pending': 1,
        'text_revision': 1,
      });
      setUpStore(first);
      final waiting = Completer<void>();
      api.waitForTranscript = waiting.future;
      final sending = syncMeetingTranscript(
        store: store,
        api: api,
        meeting: first,
        segments: lines,
        revision: 1,
      );
      await Future<void>.delayed(Duration.zero);
      expect(api.transcriptCalls, 1);
      final second = Meeting.fromRow({...first.toRow(), 'text_revision': 2});
      store.meetings[0] = second;
      expect(
        await syncMeetingTranscript(
          store: store,
          api: api,
          meeting: second,
          segments: lines,
          revision: 2,
        ),
        isFalse,
      );
      waiting.complete();
      expect(await sending, isTrue);
      expect(store.meetings.single.textSyncPending, isTrue);
      expect(
        await syncMeetingTranscript(
          store: store,
          api: api,
          meeting: second,
          segments: lines,
          revision: 2,
        ),
        isTrue,
      );
      expect(store.meetings.single.textSyncPending, isFalse);
    },
  );

  test('backoff grows and is capped', () {
    final r = Random(1);
    expect(uploadBackoff(1, r).inSeconds, lessThan(10));
    expect(uploadBackoff(20, r).inSeconds, lessThanOrEqualTo(375));
  });

  test(
    'pending transcript retries use only their own account and workspace',
    () async {
      final otherAccount = meeting(
        accountId: 'other',
        remoteId: 'remote',
        sendText: false,
      ).copyWith(textSyncPending: true);
      final otherWorkspace = meeting(
        accountId: 'owner',
        workspace: kWorkspaceOrg,
        remoteId: 'remote',
        sendText: false,
      ).copyWith(textSyncPending: true);
      for (final item in [otherAccount, otherWorkspace]) {
        final localStore = FakeStore([item], {'m1': lines});
        final client = FakeApi();
        await UploadQueue(
          store: localStore,
          api: client,
          accountId: 'owner',
        ).processOnce();
        expect(client.transcriptCalls, 0);
        expect(localStore.meetings.single.textSyncPending, isTrue);
      }
      final owned = meeting(
        accountId: 'owner',
        remoteId: 'remote',
        sendText: false,
      ).copyWith(textSyncPending: true);
      final localStore = FakeStore([owned], {'m1': lines});
      final client = FakeApi();
      await UploadQueue(
        store: localStore,
        api: client,
        accountId: 'owner',
      ).processOnce();
      expect(client.transcriptCalls, 1);
      expect(localStore.meetings.single.textSyncPending, isFalse);
    },
  );
}
