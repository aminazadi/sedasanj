import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/providers.dart';
import 'package:jalase_negar/features/meetings/application/meeting_providers.dart';
import 'package:jalase_negar/features/meetings/data/meeting.dart';
import 'package:jalase_negar/features/meetings/data/meeting_repository.dart';
import 'package:jalase_negar/features/recording/application/recorder_controller.dart';
import 'package:jalase_negar/features/settings/application/speaker_analysis_timing_controller.dart';
import 'package:jalase_negar/features/settings/application/speaker_diarization_controller.dart';
import 'package:jalase_negar/features/upload/upload_controller.dart';

import '../people/people_test_support.dart';

class _IdleRecorder extends RecorderController {
  @override
  RecorderState build() => const RecorderState();
}

class _IdleUploads extends UploadController {
  @override
  UploadState build() => const UploadState();

  @override
  Future<void> kick() async {}
}

class _FakeActions extends MeetingActions {
  _FakeActions(super.ref, super.meetingId, this.onRun);

  final Future<void> Function(String id, bool allowServer) onRun;

  @override
  Future<PreciseOutcome> runPreciseProcessing({bool allowServer = true}) async {
    await onRun(meetingId, allowServer);
    return const PreciseOutcome(PreciseStatus.done);
  }
}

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
  speakersState: 'pending',
);

void main() {
  test(
    'a meeting finishing during analysis is analysed in the same run',
    () async {
      final (db, dir) = await openTestDb();
      addTearDown(() async {
        await db.db.close();
        dir.deleteSync(recursive: true);
      });
      await db.setSetting(kSpeakerDiarizationSettingKey, '1');
      await db.setSetting(
        kSpeakerAnalysisTimingSettingKey,
        SpeakerAnalysisTiming.afterRecording.storageValue,
      );
      final repo = MeetingRepository(db);
      await repo.insert(_meeting('m1'));

      final gate = Completer<void>();
      final processed = <String>[];
      final serverAllowed = <bool>[];
      final container = ProviderContainer(
        overrides: [
          appDatabaseProvider.overrideWith((ref) async => db),
          meetingRepositoryProvider.overrideWith((ref) async => repo),
          recorderControllerProvider.overrideWith(_IdleRecorder.new),
          uploadQueueProvider.overrideWith(_IdleUploads.new),
          meetingActionsProvider.overrideWith(
            (ref, id) => _FakeActions(ref, id, (name, allowServer) async {
              serverAllowed.add(allowServer);
              processed.add(name);
              if (name == 'm1') {
                await gate.future;
              }
              await repo.setSpeakersState(name, 'done');
            }),
          ),
        ],
      );
      addTearDown(container.dispose);

      final notifier = container.read(speakerAnalysisProvider.notifier);
      // Let the controller's start-up pass begin m1.
      await Future<void>.delayed(const Duration(milliseconds: 20));
      await repo.insert(_meeting('m2'));
      // A second kick while m1 is running must not be dropped.
      unawaited(notifier.kick());
      gate.complete();
      await Future<void>.delayed(const Duration(milliseconds: 100));

      expect(processed, ['m1', 'm2']);
      expect(serverAllowed, [true, true]);
    },
  );

  test(
    'no analysis runs while speaker detection is off, and meetings are released',
    () async {
      final (db, dir) = await openTestDb();
      addTearDown(() async {
        await db.db.close();
        dir.deleteSync(recursive: true);
      });
      final repo = MeetingRepository(db);
      await repo.insert(_meeting('m1'));

      final processed = <String>[];
      final container = ProviderContainer(
        overrides: [
          appDatabaseProvider.overrideWith((ref) async => db),
          meetingRepositoryProvider.overrideWith((ref) async => repo),
          recorderControllerProvider.overrideWith(_IdleRecorder.new),
          uploadQueueProvider.overrideWith(_IdleUploads.new),
          meetingActionsProvider.overrideWith(
            (ref, id) => _FakeActions(ref, id, (name, allowServer) async {
              processed.add(name);
            }),
          ),
        ],
      );
      addTearDown(container.dispose);

      container.read(speakerAnalysisProvider);
      await Future<void>.delayed(const Duration(milliseconds: 100));

      expect(processed, isEmpty);
      expect((await repo.byId('m1'))?.speakersState, 'skipped');
      // A skipped meeting is not held back from the upload queue.
      expect(
        (await repo.uploadableMeetings()).map((meeting) => meeting.id),
        contains('m1'),
      );
    },
  );

  test(
    'live analysis releases the meeting without a whole-file pass',
    () async {
      final (db, dir) = await openTestDb();
      addTearDown(() async {
        await db.db.close();
        dir.deleteSync(recursive: true);
      });
      await db.setSetting(kSpeakerDiarizationSettingKey, '1');
      final repo = MeetingRepository(db);
      await repo.insert(_meeting('m1'));

      await repo.insert(_meeting('unlabelled'));
      await repo.appendSegments('m1', const [
        Segment(
          channel: 0,
          startMs: 0,
          endMs: 1500,
          text: 'سلام',
          speaker: 'ناشناس ۱',
        ),
      ]);

      final processed = <String>[];
      final container = ProviderContainer(
        overrides: [
          appDatabaseProvider.overrideWith((ref) async => db),
          meetingRepositoryProvider.overrideWith((ref) async => repo),
          recorderControllerProvider.overrideWith(_IdleRecorder.new),
          uploadQueueProvider.overrideWith(_IdleUploads.new),
          meetingActionsProvider.overrideWith(
            (ref, id) => _FakeActions(ref, id, (name, allowServer) async {
              processed.add(name);
            }),
          ),
        ],
      );
      addTearDown(container.dispose);

      container.read(speakerAnalysisProvider);
      await Future<void>.delayed(const Duration(milliseconds: 100));

      // The default is during recording: the live pass already did the work.
      expect(processed, isEmpty);
      expect((await repo.byId('m1'))?.speakersState, 'done');
      expect((await repo.byId('unlabelled'))?.speakersState, 'skipped');
      expect(
        (await repo.uploadableMeetings()).map((meeting) => meeting.id),
        contains('m1'),
      );
    },
  );
}
