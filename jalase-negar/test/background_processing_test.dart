import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/providers.dart';
import 'package:jalase_negar/features/meetings/application/meeting_providers.dart';
import 'package:jalase_negar/features/meetings/data/meeting_repository.dart';
import 'package:jalase_negar/features/recording/application/recorder_controller.dart';
import 'package:jalase_negar/features/upload/application/background_processing.dart';
import 'package:jalase_negar/features/upload/upload_controller.dart';

import 'people/people_test_support.dart';

class _IdleRecorder extends RecorderController {
  @override
  RecorderState build() => const RecorderState();
}

class _CapturingRecorder extends _IdleRecorder {
  @override
  bool get isCapturing => true;
}

class _IdleUploads extends UploadController {
  @override
  UploadState build() => const UploadState();

  @override
  Future<void> kick() async {}
}

class _IdleAnalysis extends SpeakerAnalysisController {
  @override
  SpeakerAnalysisState build() => const SpeakerAnalysisState();

  @override
  Future<void> kick() async {}
}

class _RunningAnalysis extends _IdleAnalysis {
  @override
  SpeakerAnalysisState build() => const SpeakerAnalysisState(running: true);
}

class _KeepAlive implements ProcessingKeepAlive {
  int starts = 0;
  int stops = 0;

  @override
  Future<void> start() async => starts++;

  @override
  Future<void> stop() async => stops++;
}

class _BacklogRepo extends MeetingRepository {
  _BacklogRepo(super.db, this.backlog);

  final ({int pendingChunks, int textSyncPending}) backlog;

  @override
  Future<({int pendingChunks, int textSyncPending})> updateBacklog() async =>
      backlog;
}

Future<ProviderContainer> _container({
  required ({int pendingChunks, int textSyncPending}) backlog,
  bool recording = false,
  bool analyzing = false,
  required ProcessingKeepAlive keepAlive,
}) async {
  final (db, dir) = await openTestDb();
  addTearDown(() async {
    await db.db.close();
    dir.deleteSync(recursive: true);
  });
  final container = ProviderContainer(
    overrides: [
      appDatabaseProvider.overrideWith((ref) async => db),
      meetingRepositoryProvider.overrideWith(
        (ref) async => _BacklogRepo(db, backlog),
      ),
      recorderControllerProvider.overrideWith(
        recording ? _CapturingRecorder.new : _IdleRecorder.new,
      ),
      uploadQueueProvider.overrideWith(_IdleUploads.new),
      speakerAnalysisProvider.overrideWith(
        analyzing ? _RunningAnalysis.new : _IdleAnalysis.new,
      ),
      processingKeepAliveProvider.overrideWithValue(keepAlive),
    ],
  );
  addTearDown(container.dispose);
  // Instantiate it: the notifier's start-up pass is what the test observes.
  container.read(backgroundProcessingProvider);
  return container;
}

Future<void> _settle() =>
    Future<void>.delayed(const Duration(milliseconds: 50));

void main() {
  test('keeps the service while audio chunks wait', () async {
    final keepAlive = _KeepAlive();
    final container = await _container(
      backlog: (pendingChunks: 2, textSyncPending: 0),
      keepAlive: keepAlive,
    );

    expect(container.read(backgroundProcessingProvider), isFalse);
    await _settle();

    expect(keepAlive.starts, 1);
    expect(keepAlive.stops, 0);
    expect(container.read(backgroundProcessingProvider), isTrue);
  });

  test('keeps the service while speakers are being analysed', () async {
    final keepAlive = _KeepAlive();
    await _container(
      backlog: (pendingChunks: 0, textSyncPending: 0),
      analyzing: true,
      keepAlive: keepAlive,
    );

    await _settle();

    expect(keepAlive.starts, 1);
    expect(keepAlive.stops, 0);
  });

  test('releases the service when nothing is left', () async {
    final keepAlive = _KeepAlive();
    final container = await _container(
      backlog: (pendingChunks: 0, textSyncPending: 0),
      keepAlive: keepAlive,
    );

    await _settle();

    expect(keepAlive.starts, 0);
    expect(keepAlive.stops, 1);
    expect(container.read(backgroundProcessingProvider), isFalse);
  });

  test('never competes with a recording', () async {
    final keepAlive = _KeepAlive();
    final container = await _container(
      backlog: (pendingChunks: 3, textSyncPending: 1),
      recording: true,
      analyzing: true,
      keepAlive: keepAlive,
    );

    await _settle();

    expect(keepAlive.starts, 0);
    expect(keepAlive.stops, 0);
    expect(container.read(backgroundProcessingProvider), isFalse);
  });

  test('the predicate needs work and no recording', () {
    expect(
      needsProcessingKeepAlive(
        recording: false,
        analyzingSpeakers: true,
        pendingChunks: 0,
        textSyncPending: 0,
      ),
      isTrue,
    );
    expect(
      needsProcessingKeepAlive(
        recording: false,
        analyzingSpeakers: false,
        pendingChunks: 1,
        textSyncPending: 0,
      ),
      isTrue,
    );
    expect(
      needsProcessingKeepAlive(
        recording: true,
        analyzingSpeakers: true,
        pendingChunks: 5,
        textSyncPending: 5,
      ),
      isFalse,
    );
    expect(
      needsProcessingKeepAlive(
        recording: false,
        analyzingSpeakers: false,
        pendingChunks: 0,
        textSyncPending: 0,
      ),
      isFalse,
    );
  });
}
