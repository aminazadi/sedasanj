import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/platform/processing_service.dart';
import '../../../core/providers.dart';
import '../../meetings/application/meeting_providers.dart';
import '../../recording/application/recorder_controller.dart';
import '../upload_controller.dart';

/// Whether unfinished local work exists that must not be frozen when the app
/// leaves the screen.
///
/// Recording is excluded on purpose: its own microphone service already keeps
/// the process alive, and the two services cannot run at the same time.
bool needsProcessingKeepAlive({
  required bool recording,
  required bool analyzingSpeakers,
  required int pendingChunks,
  required int textSyncPending,
}) =>
    !recording &&
    (analyzingSpeakers || pendingChunks > 0 || textSyncPending > 0);

/// The OS keep-alive used by [BackgroundProcessing]; overridden in tests.
abstract interface class ProcessingKeepAlive {
  Future<void> start();
  Future<void> stop();
}

class PlatformProcessingKeepAlive implements ProcessingKeepAlive {
  const PlatformProcessingKeepAlive();

  @override
  Future<void> start() => ProcessingService.start();

  @override
  Future<void> stop() => ProcessingService.stop();
}

final processingKeepAliveProvider = Provider<ProcessingKeepAlive>(
  (ref) => const PlatformProcessingKeepAlive(),
);

/// Holds the processing foreground service while uploads or speaker analysis
/// still have work, and releases it when they do not.
///
/// The work itself is driven by stored state (upload chunks, meeting speaker
/// state, server diarization tasks), so a process killed by the system simply
/// continues on the next start instead of beginning again.
class BackgroundProcessing extends Notifier<bool> {
  bool _syncing = false;
  bool _again = false;

  @override
  bool build() {
    ref.listen(uploadQueueProvider, (_, _) => _sync());
    ref.listen(speakerAnalysisProvider, (_, _) => _sync());
    Future.microtask(_sync);
    return false;
  }

  Future<void> _sync() async {
    if (_syncing) {
      _again = true;
      return;
    }
    _syncing = true;
    try {
      do {
        _again = false;
        final recording = ref
            .read(recorderControllerProvider.notifier)
            .isCapturing;
        final analyzing = ref.read(speakerAnalysisProvider).running;
        final repo = await ref.read(meetingRepositoryProvider.future);
        final backlog = await repo.updateBacklog();
        final needed = needsProcessingKeepAlive(
          recording: recording,
          analyzingSpeakers: analyzing,
          pendingChunks: backlog.pendingChunks,
          textSyncPending: backlog.textSyncPending,
        );
        final keepAlive = ref.read(processingKeepAliveProvider);
        if (needed) {
          await keepAlive.start();
        } else if (!recording) {
          // While recording, its microphone service owns the foreground slot.
          await keepAlive.stop();
        }
        if (ref.mounted) state = needed;
      } while (_again);
    } catch (_) {
      // Best effort: the queue retries on its next event.
    } finally {
      _syncing = false;
    }
  }
}

final backgroundProcessingProvider =
    NotifierProvider<BackgroundProcessing, bool>(BackgroundProcessing.new);
