import 'dart:async';
import 'dart:math';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/platform/api_client.dart';
import '../../core/providers.dart';
import '../meetings/application/meeting_providers.dart';
import '../meetings/data/meeting.dart';
import '../meetings/data/meeting_repository.dart';
import '../recording/application/recorder_controller.dart';
import '../settings/application/connection_controller.dart';
import 'upload_queue.dart';

class UploadState {
  const UploadState({
    this.running = false,
    this.connected = false,
    this.needsReconnect = false,
    this.orgNeedsReconnect = false,
    this.creditExhausted = false,
    this.lastError,
    this.tick = 0,
  });

  final bool running;
  final bool connected;
  final bool needsReconnect;

  /// The organization key was revoked; meetings chosen for the organization
  /// stay queued until the user reconnects or sends them to their own account.
  final bool orgNeedsReconnect;
  final bool creditExhausted;
  final String? lastError;

  /// Bumped after every pass so progress providers refresh.
  final int tick;
}

/// Runs [UploadQueue] whenever something may have changed: the recording
/// ended, the app started, connectivity returned, or a retry
/// delay elapsed. Passes never overlap; a kick during a pass runs one more.
class UploadController extends Notifier<UploadState> {
  Timer? _wake;
  StreamSubscription<List<ConnectivityResult>>? _connectivity;
  bool _running = false;
  bool _again = false;

  @override
  UploadState build() {
    ref.onDispose(() {
      _wake?.cancel();
      _connectivity?.cancel();
    });
    _connectivity = Connectivity().onConnectivityChanged.listen((results) {
      if (results.any((r) => r != ConnectivityResult.none)) kick();
    });
    // Resume whatever was left over from a previous run.
    Future.microtask(kick);
    return const UploadState();
  }

  Future<void> kick() async {
    if (_running) {
      _again = true;
      return;
    }
    _running = true;
    try {
      do {
        _again = false;
        await _pass();
      } while (_again);
    } finally {
      _running = false;
    }
  }

  /// Creates the meeting on the server when it has not been sent yet, so a
  /// caller (for example the precise speaker pass) can address it. Returns
  /// the remote id, or null when there is no connection or the server refuses.
  Future<String?> ensureRemoteMeeting(String meetingId) async {
    final connectionStore = await ref.read(connectionStoreProvider.future);
    final connection = await connectionStore.load();
    if (connection == null) return null;
    final repo = await ref.read(meetingRepositoryProvider.future);
    final meeting = await repo.byId(meetingId);
    if (meeting == null) return null;
    if (meeting.accountId.isNotEmpty &&
        meeting.accountId != connection.accountId) {
      return null;
    }
    final credential = await connectionStore.workspaceCredential(
      connection,
      meeting.workspace,
    );
    if (credential == null) return null;
    final queue = UploadQueue(
      store: repo,
      api: ApiClient(serverUrl: connection.serverUrl, token: credential.token),
      appVersion: await ref.read(appVersionProvider.future),
      workspace: meeting.workspace,
      accountId: connection.accountId,
      destination: credential.destination,
      origin: connection.serverUrl,
    );
    return queue.ensureRemote(meeting);
  }

  /// A meeting still marked "recording" while the recorder is idle was cut
  /// short (the final save failed, or the app was killed); it would otherwise
  /// look live forever and never be sent.
  Future<void> _closeAbandonedRecordings(MeetingRepository repo) async {
    if (ref.read(recorderControllerProvider.notifier).isCapturing) return;
    try {
      final paths = await ref.read(appPathsProvider.future);
      // Re-check: a recording may have started while the paths loaded.
      if (ref.read(recorderControllerProvider.notifier).isCapturing) return;
      if (await repo.recoverInterruptedRecordings(paths.chunksDir.path) > 0) {
        ref.invalidate(meetingsProvider);
        unawaited(ref.read(speakerAnalysisProvider.notifier).kick());
      }
    } catch (_) {
      // Retried on the next pass; sending the other meetings must go on.
    }
  }

  Future<UploadOutcome> _runQueue(
    MeetingRepository repo,
    ApiClient api,
    String workspace,
    String accountId,
    String destination,
    String origin, {
    bool cancelPersonal = false,
  }) async {
    try {
      final appVersion = await ref.read(appVersionProvider.future);
      ApiException? cancellationError;
      if (cancelPersonal) {
        final pending = await repo.pendingSendCancellations(accountId, origin);
        for (final id in pending) {
          try {
            await api.deleteMeetingByClientId(id);
            await repo.clearSendCancellation(id);
          } on ApiException catch (error) {
            if (error.requiresReconnect) {
              return UploadOutcome(
                needsReconnect: true,
                lastError: error.message,
              );
            }
            cancellationError = error;
            break;
          }
        }
        if (pending.length == 20 && cancellationError == null) _again = true;
      }
      final result = await UploadQueue(
        store: repo,
        api: api,
        appVersion: appVersion,
        workspace: workspace,
        accountId: accountId,
        destination: destination,
        origin: origin,
        prepareAudio: (meeting) async {
          final paths = await ref.read(appPathsProvider.future);
          await repo.recoverUploadAudio(
            meeting,
            paths.meetingChunksDir(meeting.id),
          );
        },
      ).processOnce();
      if (cancellationError == null) return result;
      return UploadOutcome(
        needsReconnect: result.needsReconnect,
        creditExhausted: result.creditExhausted,
        nextWake: _earlier(result.nextWake, const Duration(minutes: 1)),
        lastError: result.lastError ?? cancellationError.message,
      );
    } catch (e) {
      return UploadOutcome(
        nextWake: const Duration(seconds: 30),
        lastError:
            'ارسال به صداسنج با خطا روبه‌رو شد؛ بعداً دوباره تلاش می‌شود.',
      );
    }
  }

  static Duration? _earlier(Duration? a, Duration? b) =>
      a == null ? b : (b == null || a < b ? a : b);

  Future<void> _pass() async {
    _wake?.cancel();
    final repo = await ref.read(meetingRepositoryProvider.future);
    await _closeAbandonedRecordings(repo);
    final connectionStore = await ref.read(connectionStoreProvider.future);
    final connection = await connectionStore.load();
    if (connection == null) {
      state = UploadState(tick: state.tick + 1);
      return;
    }
    final mainWorkspace = connection.personal
        ? kWorkspacePrimary
        : kWorkspaceOrg;
    final primary = await connectionStore.workspaceCredential(
      connection,
      mainWorkspace,
    );
    final organization = connection.personal
        ? await connectionStore.workspaceCredential(connection, kWorkspaceOrg)
        : null;
    state = UploadState(running: true, connected: true, tick: state.tick);
    final results = await Future.wait([
      if (primary == null)
        Future.value(const UploadOutcome(needsReconnect: true))
      else
        _runQueue(
          repo,
          ApiClient(serverUrl: connection.serverUrl, token: primary.token),
          mainWorkspace,
          connection.accountId,
          primary.destination,
          connection.serverUrl,
          cancelPersonal: connection.personal,
        ),
      if (organization != null)
        _runQueue(
          repo,
          ApiClient(serverUrl: connection.serverUrl, token: organization.token),
          kWorkspaceOrg,
          connection.accountId,
          organization.destination,
          connection.serverUrl,
        ),
    ]);
    final outcome = results.first;
    final orgOutcome = results.length == 2
        ? results.last
        : const UploadOutcome();
    final orgNeedsReconnect =
        orgOutcome.needsReconnect ||
        (connection.personal &&
            organization == null &&
            await connectionStore.loadOrg() != null);
    state = UploadState(
      connected: true,
      needsReconnect: outcome.needsReconnect,
      orgNeedsReconnect: orgNeedsReconnect,
      creditExhausted: outcome.creditExhausted || orgOutcome.creditExhausted,
      lastError: outcome.lastError ?? orgOutcome.lastError,
      tick: state.tick + 1,
    );
    ref.invalidate(meetingsProvider);
    final wake = _earlier(
      outcome.needsReconnect ? null : outcome.nextWake,
      orgNeedsReconnect ? null : orgOutcome.nextWake,
    );
    if (wake != null) {
      _wake = Timer(wake + Duration(milliseconds: Random().nextInt(500)), kick);
    }
  }
}

final uploadQueueProvider = NotifierProvider<UploadController, UploadState>(
  UploadController.new,
);

/// (sent, total) audio chunk counts of a meeting, refreshed after each queue
/// pass.
final uploadProgressProvider = FutureProvider.family<(int, int), String>((
  ref,
  meetingId,
) async {
  ref.watch(uploadQueueProvider.select((s) => s.tick));
  final repo = await ref.watch(meetingRepositoryProvider.future);
  return repo.chunkCounts(meetingId);
});
