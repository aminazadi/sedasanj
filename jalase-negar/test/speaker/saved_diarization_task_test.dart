import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/speaker/server_diarizer.dart';
import 'package:jalase_negar/features/meetings/data/meeting.dart';
import 'package:jalase_negar/features/meetings/data/meeting_repository.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import '../people/people_test_support.dart';

SavedDiarizationTask _task({
  String remoteMeetingId = 'r1',
  DateTime? savedAt,
}) => SavedDiarizationTask(
  taskId: 'task-1',
  statusUrl: 'https://panel.test/v1/jalase-negar/meetings/r1/diarize/task-1',
  remoteMeetingId: remoteMeetingId,
  savedAt: savedAt ?? DateTime(2026, 12, 9, 10, 30),
);

Meeting _meeting(String id) => Meeting(
  id: id,
  title: id,
  createdAt: DateTime(2026, 11, 1),
  duration: const Duration(minutes: 1),
  audioPath: '/nowhere/$id.wav',
  sampleRate: 16000,
  channels: 1,
  status: MeetingStatus.recorded,
  recordingState: 'finished',
  speakersState: 'analyzing',
);

void main() {
  setUpAll(sqfliteFfiInit);

  group('SavedDiarizationTask', () {
    test('keeps every field when stored as JSON text', () {
      final original = _task();
      final loaded = SavedDiarizationTask.fromJson(
        '{"task_id":"task-1","status_url":"https://panel.test/v1/jalase-negar/meetings/r1/diarize/task-1","remote_meeting_id":"r1","saved_at":${original.savedAt.millisecondsSinceEpoch}}',
      );
      expect(loaded, isNotNull);
      expect(loaded!.taskId, 'task-1');
      expect(loaded.statusUrl, original.statusUrl);
      expect(loaded.remoteMeetingId, 'r1');
      expect(loaded.savedAt, original.savedAt);
    });

    test('rejects corrupt stored data', () {
      expect(SavedDiarizationTask.fromJson('not json'), isNull);
      expect(SavedDiarizationTask.fromJson('{"task_id":"x"}'), isNull);
    });

    test('only belongs to the same meeting and server origin', () {
      final task = _task();
      final server = Uri.parse('https://panel.test');
      expect(task.belongsTo(remoteMeetingId: 'r1', serverUrl: server), isTrue);
      expect(task.belongsTo(remoteMeetingId: 'r2', serverUrl: server), isFalse);
      expect(
        task.belongsTo(
          remoteMeetingId: 'r1',
          serverUrl: Uri.parse('https://other.test'),
        ),
        isFalse,
      );
    });

    test('expires after six hours', () {
      final task = _task();
      expect(task.isFresh(task.savedAt.add(const Duration(hours: 5))), isTrue);
      expect(task.isFresh(task.savedAt.add(const Duration(hours: 7))), isFalse);
      expect(
        task.isFresh(task.savedAt.subtract(const Duration(minutes: 1))),
        isFalse,
      );
    });
  });

  test(
    'a stored task survives a restart and is cleared with the meeting',
    () async {
      final (db, dir) = await openTestDb();
      addTearDown(() async {
        await db.db.close();
        dir.deleteSync(recursive: true);
      });
      final repo = MeetingRepository(db);
      await repo.insert(_meeting('m1'));

      expect(await repo.diarizationTask('m1'), isNull);
      await repo.saveDiarizationTask('m1', _task());

      // A new repository over the same database = a restarted app.
      final reopened = MeetingRepository(db);
      final loaded = await reopened.diarizationTask('m1');
      expect(loaded, isNotNull);
      expect(loaded!.taskId, 'task-1');
      expect(loaded.remoteMeetingId, 'r1');

      final meeting = await reopened.byId('m1');
      await reopened.delete(meeting!);
      expect(await reopened.diarizationTask('m1'), isNull);
    },
  );

  test('a saved task can be cleared without touching the meeting', () async {
    final (db, dir) = await openTestDb();
    addTearDown(() async {
      await db.db.close();
      dir.deleteSync(recursive: true);
    });
    final repo = MeetingRepository(db);
    await repo.insert(_meeting('m1'));
    await repo.saveDiarizationTask('m1', _task());

    await repo.clearDiarizationTask('m1');

    expect(await repo.diarizationTask('m1'), isNull);
    expect(await repo.byId('m1'), isNotNull);
    expect(await db.getSetting('diarization_task_m1'), isNull);
  });
}
