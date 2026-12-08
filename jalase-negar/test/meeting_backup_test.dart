import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/db/app_database.dart';
import 'package:jalase_negar/core/io/app_paths.dart';
import 'package:jalase_negar/features/local_storage/meeting_backup.dart';
import 'package:jalase_negar/features/meetings/data/meeting.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  const id = '16c32868-02f7-4e16-9827-28a018b4d463';
  const scope = (
    account: 'alice',
    origin: 'https://test.example',
    organization: '',
  );
  final random = Random(14);
  final audio = List<int>.generate(300001, (_) => random.nextInt(256));
  late Directory root;
  late AppPaths sourcePaths;
  late AppPaths targetPaths;
  late AppDatabase source;
  late AppDatabase target;
  late File archive;

  setUpAll(sqfliteFfiInit);
  setUp(() async {
    root = await Directory.systemTemp.createTemp('jalase-backup-test-');
    sourcePaths = AppPaths.at(await root.createTemp('source-'));
    targetPaths = AppPaths.at(await root.createTemp('target-'));
    source = await AppDatabase.open(
      '${sourcePaths.root.path}/source.db',
      factory: databaseFactoryFfi,
    );
    target = await AppDatabase.open(
      '${targetPaths.root.path}/target.db',
      factory: databaseFactoryFfi,
    );
    archive = File('${root.path}/archive.jnbackup');
  });
  tearDown(() async {
    await source.db.close();
    await target.db.close();
    await root.delete(recursive: true);
  });

  Future<void> seed({
    String meetingId = id,
    String account = 'alice',
    String recordingState = 'finished',
    String? remoteId = 'remote',
    String workspace = kWorkspacePrimary,
  }) async {
    final path = sourcePaths.recordingPath(meetingId);
    await File(path).parent.create(recursive: true);
    await File(path).writeAsBytes(audio);
    await source.db.insert(
      'meetings',
      Meeting(
        id: meetingId,
        title: 'جلسه آزمایشی',
        createdAt: DateTime.utc(2026, 12, 8),
        duration: const Duration(seconds: 10),
        audioPath: path,
        channels: 1,
        sampleRate: 16000,
        status: MeetingStatus.uploading,
        accountId: account,
        workspace: workspace,
        recordingState: recordingState,
        remoteMeetingId: remoteId,
        textSyncPending: true,
      ).toRow(),
    );
  }

  test(
    'preserves audio, transcript, attendees and durable upload identity',
    () async {
      await seed();
      await seed(
        meetingId: '98669e42-f31d-4c65-871e-679991427216',
        account: 'bob',
      );
      final chunk = File(
        '${sourcePaths.meetingChunksDir(id).path}/pending.wav',
      );
      await chunk.parent.create(recursive: true);
      await chunk.writeAsBytes([1, 2, 3]);
      await source.db.insert('upload_chunks', {
        'meeting_id': id,
        'seq': 3,
        'local_path': chunk.path,
        'bytes': 3,
        't_start_ms': 0,
        't_end_ms': 1000,
      });
      final derived = File(sourcePaths.multiChannelWavPath(id));
      await derived.parent.create(recursive: true);
      await derived.writeAsBytes([4, 5]);
      await source.db.insert('segments', {
        'meeting_id': id,
        'channel': 0,
        't_start_ms': 0,
        't_end_ms': 1000,
        'text': 'متن جلسه',
      });
      await source.db.insert('meeting_attendees', {
        'meeting_id': id,
        'person_id': 'a',
        'name_snapshot': 'علی',
      });
      await source.setSetting('sample-secret', 'must-not-leak');

      await MeetingBackup(source.db, sourcePaths).write(archive, scope);
      final restore = MeetingBackup(target.db, targetPaths);
      expect(await restore.restore(archive, scope), 1);
      expect(await restore.restore(archive, scope), 0);
      final row = (await target.db.query('meetings')).single;
      expect(row['id'], id);
      expect(row['remote_meeting_id'], 'remote');
      expect(row['text_sync_pending'], 0);
      final restoredAudio = File(row['audio_path'] as String);
      expect(restoredAudio.path, startsWith(targetPaths.recordingsDir.path));
      expect(await restoredAudio.readAsBytes(), orderedEquals(audio));
      final queue = (await target.db.query('upload_chunks')).single;
      expect(queue['seq'], 3);
      expect(queue['status'], 'pending');
      expect(await File(queue['local_path'] as String).readAsBytes(), [
        1,
        2,
        3,
      ]);
      expect(await File(targetPaths.multiChannelWavPath(id)).readAsBytes(), [
        4,
        5,
      ]);
      expect((await target.db.query('segments')).single['text'], 'متن جلسه');
      expect(
        (await target.db.query('meeting_attendees')).single['name_snapshot'],
        'علی',
      );
      expect(await target.getSetting('sample-secret'), isNull);
    },
  );

  test(
    'rejects a different connection and a damaged file before importing',
    () async {
      await seed();
      await MeetingBackup(source.db, sourcePaths).write(archive, scope);
      final restore = MeetingBackup(target.db, targetPaths);
      await expectLater(
        restore.restore(archive, (
          account: 'mallory',
          origin: scope.origin,
          organization: '',
        )),
        throwsA(same(BackupProblem.account)),
      );
      final bytes = await archive.readAsBytes();
      bytes[bytes.length - 40] ^= 0xFF;
      await archive.writeAsBytes(bytes);
      await expectLater(
        restore.restore(archive, scope),
        throwsA(same(BackupProblem.invalid)),
      );
      expect(await target.db.query('meetings'), isEmpty);
      expect(await targetPaths.recordingsDir.exists(), isFalse);
    },
  );

  test(
    'refuses a live recording and an unsent meeting with missing audio',
    () async {
      await seed(recordingState: 'recording', remoteId: null);
      final backup = MeetingBackup(source.db, sourcePaths);
      await expectLater(
        backup.write(archive, scope),
        throwsA(same(BackupProblem.recording)),
      );
      await source.db.update('meetings', {'recording_state': 'finished'});
      await File(sourcePaths.recordingPath(id)).delete();
      await expectLater(
        backup.write(archive, scope),
        throwsA(same(BackupProblem.files)),
      );
    },
  );

  test(
    'leaves existing records untouched and rolls back a file collision',
    () async {
      await seed();
      final derived = File(sourcePaths.multiChannelWavPath(id));
      await derived.parent.create(recursive: true);
      await derived.writeAsBytes([1]);
      final existing = File(targetPaths.multiChannelWavPath(id));
      await existing.parent.create(recursive: true);
      await existing.writeAsBytes([2]);
      await MeetingBackup(source.db, sourcePaths).write(archive, scope);
      await expectLater(
        MeetingBackup(target.db, targetPaths).restore(archive, scope),
        throwsA(same(BackupProblem.files)),
      );
      expect(await target.db.query('meetings'), isEmpty);
      expect(await targetPaths.recordingsDir.list().toList(), isEmpty);
      expect(await existing.readAsBytes(), [2]);
    },
  );

  test(
    'restores a different organization as local and preserves its audio',
    () async {
      await seed(workspace: kWorkspaceOrg);
      await MeetingBackup(source.db, sourcePaths).write(archive, (
        account: scope.account,
        origin: scope.origin,
        organization: 'old-link',
      ));
      final targetScope = (
        account: scope.account,
        origin: scope.origin,
        organization: 'different-link',
      );
      expect(
        await MeetingBackup(
          target.db,
          targetPaths,
        ).restore(archive, targetScope),
        1,
      );
      final row = (await target.db.query('meetings')).single;
      expect(row['workspace'], kWorkspaceLocal);
      expect(row['remote_meeting_id'], isNull);
      expect(row['send_text'], 0);
      expect(await File(row['audio_path'] as String).exists(), isTrue);
    },
  );

  test(
    'recovers interrupted file promotion without deleting a collision',
    () async {
      final stage = await targetPaths.root.createTemp('.meeting-restore-');
      await targetPaths.recordingsDir.create();
      final moved = File(targetPaths.recordingPath(id));
      await moved.writeAsBytes([1]);
      final existing = File(targetPaths.recordingPath('already-exists'));
      await existing.writeAsBytes([2]);
      await File('${stage.path}/staged-collision').writeAsBytes([3]);
      await File('${stage.path}/promotion.jsonl').writeAsString(
        [
          jsonEncode([id, 'moved', 'recordings/$id.wav']),
          jsonEncode([id, 'staged-collision', 'recordings/already-exists.wav']),
          'incomplete record',
        ].join('\n'),
      );

      await MeetingBackup(target.db, targetPaths).recoverInterruptedRestore();

      expect(await moved.exists(), isFalse);
      expect(await existing.readAsBytes(), [2]);
      expect(await stage.exists(), isFalse);
    },
  );

  test(
    'allows Persian private folder names and confines them to recordings',
    () {
      expect(
        sourcePaths.privateRecordingDirectory('جلسه ۱').parent.path,
        sourcePaths.recordingsDir.path,
      );
      expect(
        () => sourcePaths.privateRecordingDirectory('../private'),
        throwsArgumentError,
      );
    },
  );
}
