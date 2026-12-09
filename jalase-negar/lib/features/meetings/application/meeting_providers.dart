import 'dart:async';
import 'dart:io';
import 'dart:math' as math;
import 'dart:isolate';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:uuid/uuid.dart';

import '../../../core/models/model_catalog.dart';
import '../../../core/platform/cpu_budget.dart';
import '../../../core/providers.dart';
import '../../../core/platform/api_client.dart';
import '../../../core/speaker/overlap_planner.dart' show SpeakerTurn;
import '../../../core/speaker/server_diarizer.dart';
import '../../people/application/people_providers.dart';
import '../../recording/application/recorder_controller.dart';
import '../data/precise_labels.dart';
import '../data/precise_processor.dart';
import '../../settings/application/connection_controller.dart';
import '../../settings/application/server_diarization_controller.dart';
import '../../settings/application/speaker_diarization_controller.dart';
import '../../upload/upload_controller.dart';
import '../../upload/upload_queue.dart';
import '../data/meeting_repository.dart';
import '../data/attendee.dart';
import '../data/meeting.dart';
import 'meeting_sync.dart';
import '../data/speaker_discovery.dart' as discovery;
import '../data/speaker_edit.dart';
import '../../people/data/person.dart';
import '../data/transcript_edit.dart';

/// Whether SedaSanj already holds this meeting's text (so an edit must be
/// sent there too). A text being uploaded right now is not editable at all.
bool isTextSentToServer(Meeting meeting) =>
    meeting.remoteMeetingId != null &&
    (meeting.status == MeetingStatus.processing ||
        meeting.status == MeetingStatus.uploaded ||
        meeting.status == MeetingStatus.complete);

/// Whether the "send to SedaSanj" action applies: the text was never sent
/// (switch off, nothing left to retry) or the last send failed.
bool canSendMeetingText(Meeting meeting, {required bool hasText}) =>
    hasText &&
    !meeting.analyzingSpeakers &&
    (meeting.status == MeetingStatus.failed ||
        ((meeting.status == MeetingStatus.recorded ||
                meeting.status == MeetingStatus.transcribed) &&
            !meeting.sendText));

enum TranscriptSaveResult {
  /// Stored on the phone; SedaSanj has no copy to update.
  saved,

  /// Stored on the phone and sent to SedaSanj.
  synced,

  /// Stored on the phone; sending to SedaSanj failed and can be retried.
  savedOnDevice,

  /// Nothing was stored.
  failed,
}

class TranscriptSave {
  const TranscriptSave(this.result, [this.problem]);

  final TranscriptSaveResult result;

  /// Why sending failed, as text for the user.
  final String? problem;

  bool get stored => result != TranscriptSaveResult.failed;
}

/// The server connection used to send an edited text; null when the app is
/// not paired. Overridden in tests.
final textSyncApiProvider =
    FutureProvider.family<MeetingUploadApi?, (String, String, String?)>((
      ref,
      owner,
    ) async {
      ref.watch(connectionControllerProvider);
      ref.watch(orgLinkProvider);
      final store = await ref.watch(connectionStoreProvider.future);
      final connection = await store.load();
      if (connection == null || connection.accountId != owner.$2) return null;
      final credential = await store.workspaceCredential(connection, owner.$1);
      if (credential == null ||
          (owner.$3 != credential.destination &&
              (owner.$1 != kWorkspacePrimary || owner.$3 != null))) {
        return null;
      }
      return ApiClient(
        serverUrl: connection.serverUrl,
        token: credential.token,
      );
    });

/// Runs the whole-recording speaker analysis. Overridden in tests.
final preciseRunnerProvider = Provider<PreciseRunner>(
  (ref) => runPreciseInIsolate,
);

/// Talks to the platform's diarization proxy. Overridden in tests.
final serverDiarizationClientProvider = Provider<ServerDiarizationClient>(
  (ref) => ServerDiarizationClient(),
);

final speakerProgressProvider =
    NotifierProvider<SpeakerProgress, Map<String, int>>(SpeakerProgress.new);

class SpeakerProgress extends Notifier<Map<String, int>> {
  @override
  Map<String, int> build() => {};

  void set(String id, int progress) => state = {...state, id: progress};

  void clear(String id) => state = {...state}..remove(id);
}

/// Builds voiceprints from a meeting's audio. Overridden in tests.
final voiceprintExtractorProvider = Provider<VoiceprintExtractor>(
  (ref) => extractVoiceprintsInIsolate,
);

enum NameSpeakerStatus {
  /// A person was created (or found) and the lines were given to them.
  done,

  /// The lines were given to an existing person, but no voiceprint was
  /// added (model not installed, or too little clean speech).
  assignedWithoutVoiceprint,

  /// The speaker model is not installed.
  needsModels,

  /// Too little clean speech from this voice to make a voiceprint.
  tooShort,

  /// The recording is still being recorded or uploaded.
  busy,

  /// Nothing was changed.
  failed,
}

enum PreciseStatus {
  /// Speakers were re-labelled.
  done,

  /// The embedding or segmentation model is not installed.
  needsModels,

  /// The recording is longer than the precise pass can hold in memory.
  tooLong,

  /// Speaker detection is turned off in Settings.
  disabled,

  /// The meeting cannot be processed right now (recording, uploading).
  busy,

  /// The analysis failed; nothing was changed.
  failed,
}

class PreciseOutcome {
  const PreciseOutcome(this.status, {this.changedLines = 0});

  final PreciseStatus status;

  /// Lines whose speaker changed.
  final int changedLines;
}

class MeetingActions {
  MeetingActions(this.ref, this.meetingId);

  final Ref ref;
  final String meetingId;

  Future<void> renameMeeting(String title) async {
    final trimmed = title.trim();
    if (trimmed.isEmpty) return;
    final repo = await ref.read(meetingRepositoryProvider.future);
    final meeting = await repo.byId(meetingId);
    if (meeting == null) return;
    await repo.update(meeting.copyWith(title: trimmed, error: meeting.error));
    ref.invalidate(meetingsProvider);
    ref.invalidate(meetingDetailProvider(meetingId));
  }

  /// Sends this meeting's transcript now (works even when the settings
  /// switch was off while it was recorded).
  Future<bool> sendText({
    required String workspace,
    required String destination,
  }) async {
    final repo = await ref.read(meetingRepositoryProvider.future);
    final meeting = await repo.byId(meetingId);
    final store = await ref.read(connectionStoreProvider.future);
    final connection = await store.load();
    if (meeting == null ||
        connection == null ||
        (meeting.accountId.isNotEmpty &&
            meeting.accountId != connection.accountId)) {
      return false;
    }
    final credential = await store.workspaceCredential(connection, workspace);
    if (credential == null || credential.destination != destination) {
      return false;
    }
    if (meeting.remoteMeetingId != null &&
        meeting.status == MeetingStatus.failed &&
        meeting.workspace == kWorkspacePrimary &&
        workspace == kWorkspacePrimary &&
        (meeting.destination == null || meeting.destination == destination)) {
      final api = ApiClient(
        serverUrl: connection.serverUrl,
        token: credential.token,
      );
      final remote = await api.status(meeting.remoteMeetingId!);
      if (remote.status.startsWith('failed') || remote.status == 'processing') {
        await api.retryPersonalMeeting(meeting.remoteMeetingId!);
        await repo.setStatus(meetingId, MeetingStatus.processing);
      } else if (remote.status == 'complete') {
        await repo.setStatus(meetingId, MeetingStatus.complete);
      } else if (await repo.requestSend(
            meetingId,
            workspace: workspace,
            accountId: connection.accountId,
            destination: destination,
            origin: connection.serverUrl,
          ) ==
          0) {
        return false;
      }
    } else if (await repo.requestSend(
          meetingId,
          workspace: workspace,
          accountId: connection.accountId,
          destination: destination,
          origin: connection.serverUrl,
        ) ==
        0) {
      return false;
    }
    ref.invalidate(meetingsProvider);
    ref.invalidate(meetingDetailProvider(meetingId));
    ref.read(uploadQueueProvider.notifier).kick();
    return true;
  }

  /// Saves the edited transcript text: one segment per line, keeping the
  /// timing of the lines that were kept. When the text was already sent to
  /// SedaSanj and [settle] is set, the edit is sent too, so the panel text and
  /// minutes follow; autosaves in between only store it on the phone.
  Future<TranscriptSave> saveTranscript(
    String text, {
    bool settle = true,
  }) async {
    final repo = await ref.read(meetingRepositoryProvider.future);
    final meeting = await repo.byId(meetingId);
    if (meeting == null || meeting.status == MeetingStatus.uploading) {
      return const TranscriptSave(TranscriptSaveResult.failed);
    }
    final edited = applyTranscriptEdit(await repo.segments(meetingId), text);
    return _storeSegments(repo, meeting, edited, settle: settle);
  }

  /// Stores segments changed outside the text editor (speakers chosen by
  /// hand, a line split between two speakers). Like a text edit, it is sent to
  /// SedaSanj when the text was already there.
  Future<TranscriptSave> saveSegments(
    List<Segment> segments, {
    bool settle = true,
  }) async {
    final repo = await ref.read(meetingRepositoryProvider.future);
    final meeting = await repo.byId(meetingId);
    if (meeting == null || meeting.status == MeetingStatus.uploading) {
      return const TranscriptSave(TranscriptSaveResult.failed);
    }
    return _storeSegments(repo, meeting, segments, settle: settle);
  }

  Future<TranscriptSave> _storeSegments(
    MeetingRepository repo,
    Meeting meeting,
    List<Segment> edited, {
    required bool settle,
  }) async {
    final sync = isTextSentToServer(meeting);
    final revision = await repo.saveEditedSegments(
      meetingId,
      edited,
      sync: sync,
    );
    ref.invalidate(meetingPreviewProvider(meetingId));
    var result = const TranscriptSave(TranscriptSaveResult.saved);
    if (sync && settle) {
      result = await _pushText(repo, meeting, edited, revision: revision);
    }
    ref.invalidate(meetingsProvider);
    ref.invalidate(meetingDetailProvider(meetingId));
    return result;
  }

  /// Layer B: analyses the whole recording, then re-labels the speakers of
  /// every line the user did not label by hand. Text and times are untouched.
  ///
  /// While it runs the meeting is marked "analyzing" (the list and the detail
  /// screen show the loading mark and nothing is sent); afterwards it is
  /// released to the upload queue whatever the outcome, so a missing model or
  /// a failed analysis never holds a meeting back for good.
  Future<PreciseOutcome> runPreciseProcessing({bool allowServer = true}) async {
    final repo = await ref.read(meetingRepositoryProvider.future);
    final meeting = await repo.byId(meetingId);
    if (meeting == null ||
        meeting.status == MeetingStatus.recording ||
        meeting.status == MeetingStatus.uploading ||
        ref.read(speakerProgressProvider).containsKey(meetingId)) {
      return const PreciseOutcome(PreciseStatus.busy);
    }
    if (!await ref.read(speakerDiarizationEnabledProvider.future)) {
      return const PreciseOutcome(PreciseStatus.disabled);
    }
    ref.read(speakerProgressProvider.notifier).set(meetingId, 0);
    await repo.setSpeakersState(meetingId, 'analyzing');
    ref.invalidate(meetingsProvider);
    ref.invalidate(meetingDetailProvider(meetingId));
    var nextState = 'failed';
    try {
      final outcome = await _runPrecise(
        repo,
        meeting,
        allowServer: allowServer,
      );
      nextState = outcome.status == PreciseStatus.done ? 'done' : 'failed';
      return outcome;
    } on PreciseCancelled {
      nextState = 'pending';
      return const PreciseOutcome(PreciseStatus.busy);
    } catch (_) {
      return const PreciseOutcome(PreciseStatus.failed);
    } finally {
      await repo.setSpeakersState(meetingId, nextState);
      ref.read(speakerProgressProvider.notifier).clear(meetingId);
      ref.invalidate(meetingsProvider);
      ref.invalidate(meetingDetailProvider(meetingId));
      ref.read(uploadQueueProvider.notifier).kick();
    }
  }

  Future<PreciseOutcome> _runPrecise(
    MeetingRepository repo,
    Meeting meeting, {
    required bool allowServer,
  }) async {
    final store = await ref.read(modelStoreProvider.future);
    const embedding = ModelCatalog.speakerEmbedding;
    const segmentation = ModelCatalog.speakerSegmentation;
    if (!await store.isInstalled(embedding)) {
      return const PreciseOutcome(PreciseStatus.needsModels);
    }
    // Server first: it keeps labels consistent and keeps the phone cool. The
    // on-device diarizer is the fallback when the server is off, not paired,
    // busy, or the task fails.
    final people = await ref.read(peopleRepositoryProvider.future);
    final voices = await people.enrolledVoices(
      modelId: embedding.id,
      modelVersion: ModelCatalog.speakerEmbeddingVersion,
    );
    final present = {
      for (final a in await repo.attendees(meeting.id)) a.personId,
    };
    final PreciseAnalysis analysis;
    final progress = ReceivePort();
    final notifier = ref.read(speakerProgressProvider.notifier);
    // sherpa reports progress only while it embeds, not during the (long)
    // segmentation pass, so the bar would sit at 0. Until real progress
    // arrives, creep towards 40 % from the elapsed time.
    var real = 0;
    final clock = Stopwatch()..start();
    final audioSeconds = math.max(1, meeting.duration.inSeconds);
    // Progress must only ever move forward: stray 0 / out-of-order messages
    // from the isolate must never rewind the bar. Track the high-water mark.
    int progressNow() => ref.read(speakerProgressProvider)[meetingId] ?? 0;
    void advance(int value) {
      final next = value > progressNow() ? value : progressNow();
      if (next != progressNow()) notifier.set(meetingId, next);
      if (value > real && value > 0) real = value;
    }
    final estimator = Timer.periodic(const Duration(seconds: 1), (_) {
      final seconds = clock.elapsedMilliseconds / 1000;
      final guess = (40 * (1 - math.exp(-seconds / (audioSeconds * 0.15))))
          .floor();
      if (real == 0 && guess > progressNow()) notifier.set(meetingId, guess);
    });
    final subscription = progress.listen((value) {
      if (value is int) {
        if (value <= 0) return; // never rewind to 0
        advance(value);
      }
    });
    try {
      final serverTurns = allowServer
          ? await _serverTurns(meeting)
          : const <SpeakerTurn>[];
      if (serverTurns.isEmpty) {
        // The on-device fallback needs the whole waveform in memory.
        if (meeting.duration > kPreciseMaxDuration) {
          return const PreciseOutcome(PreciseStatus.tooLong);
        }
        if (!await store.isInstalled(segmentation)) {
          return const PreciseOutcome(PreciseStatus.needsModels);
        }
      }
      analysis = await ref.read(preciseRunnerProvider)(
        PreciseRequest(
          wavPath: meeting.audioPath,
          segmentationModelPath: store.filePath(
            segmentation,
            segmentation.files[0],
          ),
          embeddingModelPath: store.filePath(embedding, embedding.files[0]),
          progressPort: progress.sendPort,
          serverTurns: serverTurns.isEmpty ? null : serverTurns,
          threads: (await ref.read(cpuBudgetProvider.future)).analysisThreads,
          enrolled: [
            for (final v in voices)
              v.asPreferred(present.contains(v.personId)).toMap(),
          ],
        ),
      );
    } on PreciseCancelled {
      rethrow;
    } on FormatException catch (e) {
      return PreciseOutcome(
        e.message == 'recording_too_long'
            ? PreciseStatus.tooLong
            : PreciseStatus.failed,
      );
    } catch (_) {
      return const PreciseOutcome(PreciseStatus.failed);
    } finally {
      estimator.cancel();
      await subscription.cancel();
      progress.close();
    }
    // Read the lines only now: the user may have edited while it ran.
    final current = await repo.segments(meetingId);
    if (analysis.turns.isEmpty) {
      return const PreciseOutcome(PreciseStatus.failed);
    }
    final relabelled = applyPreciseLabels(current, analysis);
    var changed = 0;
    for (var i = 0; i < current.length; i++) {
      if (current[i].labeledText != relabelled[i].labeledText ||
          current[i].overlap != relabelled[i].overlap ||
          current[i].speakerPersonId != relabelled[i].speakerPersonId ||
          current[i].speaker2PersonId != relabelled[i].speaker2PersonId ||
          current[i].speakerConfidence != relabelled[i].speakerConfidence) {
        changed++;
      }
    }
    if (changed > 0) await saveSegments(relabelled);
    return PreciseOutcome(PreciseStatus.done, changedLines: changed);
  }

  /// Whole-recording diarization on the platform, or an empty list when the
  /// server is off, not reachable, or still busy.
  Future<List<SpeakerTurn>> _serverTurns(Meeting meeting) async {
    if (!meeting.sendText) return const [];
    try {
      if (!await ref.read(serverDiarizationEnabledProvider.future)) {
        return const [];
      }
      final remoteId =
          meeting.remoteMeetingId ??
          await ref
              .read(uploadQueueProvider.notifier)
              .ensureRemoteMeeting(meeting.id);
      if (remoteId == null) return const [];
      final audio = File(meeting.audioPath);
      if (!await audio.exists()) return const [];
      final connectionStore = await ref.read(connectionStoreProvider.future);
      final connection = await connectionStore.load();
      if (connection == null) return const [];
      if (meeting.accountId.isNotEmpty &&
          meeting.accountId != connection.accountId) {
        return const [];
      }
      final organization = meeting.workspace == kWorkspaceOrg;
      final credential = await connectionStore.workspaceCredential(
        connection,
        meeting.workspace,
      );
      if (credential == null ||
          (meeting.destination != credential.destination &&
              (meeting.workspace != kWorkspacePrimary ||
                  meeting.destination != null))) {
        return const [];
      }
      final endpoint = serverDiarizationEndpoint(
        serverUrl: connection.serverUrl,
        meetingId: remoteId,
        organization: organization,
      );
      // Uploading and diarizing a three-hour meeting takes longer than a short
      // one. The estimate is deliberately generous; a connection that is truly
      // down fails in submit(), not here. ⚠ needs lab timing on the real server.
      final timeout = Duration(
        minutes: (meeting.duration.inMinutes ~/ 4 + 15).clamp(20, 90),
      );
      final client = ref.read(serverDiarizationClientProvider);
      final repo = await ref.read(meetingRepositoryProvider.future);
      // A task stored before the app closed is polled again: the server kept
      // working, so the audio is not sent a second time.
      final saved = await repo.diarizationTask(meeting.id);
      if (saved != null) {
        if (!saved.isFresh(DateTime.now()) ||
            !saved.belongsTo(
              remoteMeetingId: remoteId,
              serverUrl: Uri.parse(connection.serverUrl),
            )) {
          await repo.clearDiarizationTask(meeting.id);
        } else {
          try {
            final turns = await client
                .wait(
                  saved.toTask(),
                  apiKey: credential.token,
                  timeout: timeout,
                )
                .timeout(timeout + const Duration(minutes: 1));
            await repo.clearDiarizationTask(meeting.id);
            return turns;
          } on TimeoutException {
            // The server may still be working on it; keep the task for the
            // next run instead of starting over.
            return const [];
          } on Object {
            // Gone or failed on the server: start a fresh task below.
            await repo.clearDiarizationTask(meeting.id);
          }
        }
      }
      final bytes = await audio.length();
      final elapsed = Stopwatch()..start();
      try {
        final task = await client.submit(
          endpoint: endpoint,
          apiKey: credential.token,
          audioFile: audio,
        );
        if (task.hasTurns) return task.turns;
        final statusUrl = task.statusUrl;
        if (statusUrl != null) {
          await repo.saveDiarizationTask(
            meeting.id,
            SavedDiarizationTask(
              taskId: task.taskId,
              statusUrl: statusUrl.toString(),
              remoteMeetingId: remoteId,
              savedAt: DateTime.now(),
            ),
          );
        }
        final turns = await client
            .wait(task, apiKey: credential.token, timeout: timeout)
            .timeout(timeout + const Duration(minutes: 1));
        await repo.clearDiarizationTask(meeting.id);
        return turns;
      } finally {
        debugPrint(
          'JN-SPEAKER: server audio bytes=$bytes elapsed_ms=${elapsed.elapsedMilliseconds}',
        );
      }
    } catch (error) {
      // Do not log request details or credentials.
      debugPrint(
        'JN-SPEAKER: server diarization failed; using local fallback (${error.runtimeType})',
      );
      return const [];
    }
  }

  /// Turns an unnamed voice of this meeting into a person: its clean speech
  /// becomes the voiceprints, and every line of that voice gets the name.
  /// [consentGiven] must be true: the person agreed to their voice being kept.
  Future<NameSpeakerStatus> nameDetectedSpeaker({
    required String label,
    required String name,
    required PersonVisibility visibility,
    required bool consentGiven,
    Person? existingPerson,
    bool addVoiceprints = true,
    discovery.SpeakerSample? sample,
  }) async {
    final cleanName = name.trim();
    if (existingPerson == null && (!consentGiven || cleanName.isEmpty)) {
      return NameSpeakerStatus.failed;
    }
    final repo = await ref.read(meetingRepositoryProvider.future);
    final meeting = await repo.byId(meetingId);
    if (meeting == null ||
        meeting.status == MeetingStatus.recording ||
        meeting.status == MeetingStatus.uploading) {
      return NameSpeakerStatus.busy;
    }
    // An existing person already consented; the lines are theirs even when no
    // voiceprint can be added.
    Future<NameSpeakerStatus> assignOnly(Person person) async {
      final current = await repo.segments(meetingId);
      await saveSegments(
        discovery.nameDetectedSpeaker(
          current,
          label,
          SpeakerChoice(name: person.name, personId: person.clientId),
          sample: sample,
        ),
      );
      return NameSpeakerStatus.assignedWithoutVoiceprint;
    }

    // Too little clean speech for a voiceprint: the name is still worth
    // having, so a new person is created (without a voiceprint, which can be
    // added later from their page) and the lines are named.
    Future<NameSpeakerStatus> assignWithoutVoiceprint() async {
      final existing = existingPerson;
      if (existing != null) return assignOnly(existing);
      final people = await ref.read(peopleRepositoryProvider.future);
      final created = await people.create(
        name: cleanName,
        visibility: visibility,
        consentAt: DateTime.now(),
        consentVersion: kSpeakerConsentVersion,
      );
      ref.read(peopleActionsProvider).samplesAdded();
      return assignOnly(created);
    }

    final store = await ref.read(modelStoreProvider.future);
    const embedding = ModelCatalog.speakerEmbedding;
    if (existingPerson != null && !addVoiceprints) {
      final status = await assignOnly(existingPerson);
      return status == NameSpeakerStatus.assignedWithoutVoiceprint
          ? NameSpeakerStatus.done
          : status;
    }
    if (!await store.isInstalled(embedding)) {
      if (existingPerson != null) return assignOnly(existingPerson);
      return NameSpeakerStatus.needsModels;
    }
    final segments = await repo.segments(meetingId);
    final groups = discovery.voiceprintGroups(segments, label, sample: sample);
    if (groups.isEmpty) return assignWithoutVoiceprint();
    final List<ExtractedVoiceprint> samples;
    try {
      samples = await ref.read(voiceprintExtractorProvider)(
        VoiceprintRequest(
          wavPath: meeting.audioPath,
          embeddingModelPath: store.filePath(embedding, embedding.files[0]),
          groups: groups,
          threads: (await ref.read(cpuBudgetProvider.future)).voiceprintThreads,
        ),
      );
    } catch (_) {
      if (existingPerson != null) return assignOnly(existingPerson);
      return NameSpeakerStatus.failed;
    }
    if (samples.isEmpty) return assignWithoutVoiceprint();
    final people = await ref.read(peopleRepositoryProvider.future);
    final person =
        existingPerson ??
        await people.create(
          name: cleanName,
          visibility: visibility,
          consentAt: DateTime.now(),
          consentVersion: kSpeakerConsentVersion,
        );
    const uuid = Uuid();
    await people.addVoiceprints(person.clientId, [
      for (final sample in samples)
        Voiceprint(
          clientId: uuid.v4(),
          personId: person.clientId,
          modelId: embedding.id,
          modelVersion: ModelCatalog.speakerEmbeddingVersion,
          embedding: sample.embedding,
          createdAt: DateTime.now(),
          durationMs: sample.durationMs,
        ),
    ]);
    // Alike samples are thinned to three per voice condition (and twelve per
    // person); enrolment readings stay.
    await people.pruneVoiceprints(person.clientId);
    ref.read(peopleActionsProvider).samplesAdded();
    // Read the lines only now: the user may have edited while this ran.
    final current = await repo.segments(meetingId);
    await saveSegments(
      discovery.nameDetectedSpeaker(
        current,
        label,
        SpeakerChoice(name: person.name, personId: person.clientId),
      ),
    );
    return NameSpeakerStatus.done;
  }

  /// Sends the stored text again after an edit could not reach SedaSanj.
  Future<TranscriptSave> retryTextSync() async {
    final repo = await ref.read(meetingRepositoryProvider.future);
    final meeting = await repo.byId(meetingId);
    if (meeting == null || !isTextSentToServer(meeting)) {
      return const TranscriptSave(TranscriptSaveResult.failed);
    }
    final result = await _pushText(
      repo,
      meeting,
      await repo.segments(meetingId),
      revision: meeting.textRevision,
    );
    ref.invalidate(meetingsProvider);
    ref.invalidate(meetingDetailProvider(meetingId));
    return result;
  }

  Future<TranscriptSave> _pushText(
    MeetingRepository repo,
    Meeting meeting,
    List<Segment> segments, {
    required int revision,
  }) async {
    final api = await ref.read(
      textSyncApiProvider((
        meeting.workspace,
        meeting.accountId,
        meeting.destination,
      )).future,
    );
    String? problem;
    if (api == null) {
      problem = 'اپ به صداسنج وصل نیست.';
    } else {
      try {
        final sent = await syncMeetingTranscript(
          store: repo,
          api: api,
          meeting: meeting,
          segments: segments,
          revision: revision,
        );
        ref.read(uploadQueueProvider.notifier).kick();
        return TranscriptSave(
          sent
              ? TranscriptSaveResult.synced
              : TranscriptSaveResult.savedOnDevice,
        );
      } on ApiException catch (e) {
        problem = e.message;
      }
    }
    await repo.setTextSyncPending(meeting.id, true, revision: revision);
    ref.read(uploadQueueProvider.notifier).kick();
    return TranscriptSave(TranscriptSaveResult.savedOnDevice, problem);
  }

  Future<bool> retryAudio() async {
    final repo = await ref.read(meetingRepositoryProvider.future);
    final meeting = await repo.byId(meetingId);
    if (meeting == null ||
        meeting.remoteMeetingId == null ||
        !await File(meeting.audioPath).exists()) {
      return false;
    }
    final api = await ref.read(
      textSyncApiProvider((
        meeting.workspace,
        meeting.accountId,
        meeting.destination,
      )).future,
    );
    if (api == null) return false;
    await repo.requestAudioRetry(meeting.id);
    ref.invalidate(meetingDetailProvider(meeting.id));
    ref.read(uploadQueueProvider.notifier).kick();
    return true;
  }

  Future<void> deleteMeeting() async {
    final repo = await ref.read(meetingRepositoryProvider.future);
    final meeting = await repo.byId(meetingId);
    if (meeting == null) return;
    final store = await ref.read(connectionStoreProvider.future);
    final connection = await store.load();
    final credential = connection == null
        ? null
        : await store.workspaceCredential(connection, kWorkspacePrimary);
    final verifiedOrigin =
        connection?.accountId == meeting.accountId &&
            credential != null &&
            (meeting.destination == null ||
                meeting.destination == credential.destination)
        ? connection?.serverUrl
        : null;
    final cancelOrigin =
        meeting.workspace == kWorkspacePrimary &&
            meeting.accountId.isNotEmpty &&
            (meeting.remoteMeetingId != null || meeting.sendText)
        ? meeting.sendOrigin ?? verifiedOrigin
        : null;
    final paths = await ref.read(appPathsProvider.future);
    final chunksDir = paths.meetingChunksDir(meetingId);
    if (await chunksDir.exists()) await chunksDir.delete(recursive: true);
    await repo.delete(
      meeting,
      cancelOrigin: cancelOrigin,
      extraFiles: [
        paths.multiChannelWavPath(meetingId),
        for (var ch = 0; ch < meeting.channels; ch++)
          paths.channelWavPath(meetingId, ch),
      ],
    );
    if (cancelOrigin != null && connection != null) {
      final scope = ref
          .read(meetingSyncScopesProvider)
          .where(
            (scope) =>
                scope.workspace == kWorkspacePrimary &&
                scope.connection.accountId == meeting.accountId &&
                scope.connection.serverUrl == cancelOrigin,
          )
          .firstOrNull;
      if (scope != null) {
        for (final entry
            in ref.read(meetingSyncProvider(scope)).value ??
                const <SyncedMeeting>[]) {
          if (entry.matchesLocal(meeting)) {
            ref.read(removedCloudMeetingsProvider.notifier).hide(entry.id);
          }
        }
      }
    }
    ref.invalidate(meetingsProvider);
    ref.invalidate(meetingDetailProvider(meetingId));
    ref.read(uploadQueueProvider.notifier).kick();
  }
}

final meetingActionsProvider = Provider.family<MeetingActions, String>(
  MeetingActions.new,
);

/// People chosen as present when the meeting was recorded.
final meetingAttendeesProvider = FutureProvider.family<List<Attendee>, String>((
  ref,
  meetingId,
) async {
  final repo = await ref.watch(meetingRepositoryProvider.future);
  return repo.attendees(meetingId);
});

final meetingsProvider = FutureProvider<List<Meeting>>((ref) async {
  final repo = await ref.watch(meetingRepositoryProvider.future);
  return repo.all();
});

/// The local copy takes precedence so its recording and edits stay available.
final visibleMeetingsProvider = Provider<AsyncValue<List<Meeting>>>((ref) {
  final local = ref.watch(meetingsProvider);
  final suppressed = ref.watch(removedCloudMeetingsProvider);
  final cloud = [
    for (final scope in ref.watch(meetingSyncScopesProvider))
      ...ref.watch(meetingSyncProvider(scope)).value ?? const <SyncedMeeting>[],
  ];
  if (cloud.isEmpty) return local;
  return local.whenData((meetings) {
    final byId = {for (final meeting in meetings) meeting.id: meeting};
    final byRemoteId = <String, List<Meeting>>{};
    for (final meeting in meetings) {
      final id = meeting.remoteMeetingId;
      if (id != null) byRemoteId.putIfAbsent(id, () => []).add(meeting);
    }
    return [
      ...meetings,
      for (final entry in cloud)
        if (!suppressed.contains(entry.id) &&
            ![
              if (byId[entry.remote.clientId] case final meeting?) meeting,
              ...byRemoteId[entry.remote.id] ?? const <Meeting>[],
            ].any(entry.matchesLocal))
          entry.toMeeting(),
    ]..sort((a, b) {
      final time = b.createdAt.compareTo(a.createdAt);
      return time != 0 ? time : a.id.compareTo(b.id);
    });
  });
});

/// One-line transcript preview of a meeting for the list; reloads when the
/// meeting's status changes (e.g. transcription finished).
final meetingPreviewProvider = FutureProvider.family<String, String>((
  ref,
  meetingId,
) async {
  ref.watch(
    meetingsProvider.select(
      (a) => a.value?.where((m) => m.id == meetingId).firstOrNull?.status,
    ),
  );
  final repo = await ref.watch(meetingRepositoryProvider.future);
  return repo.previewText(meetingId);
});

/// Ids of meetings whose transcript text contains the query. It does not
/// watch [meetingsProvider]: that provider is flushed while the list screen
/// builds, and a dependent invalidating itself then throws "setState() called
/// during build". The screen refreshes it after the frame instead.
final transcriptMatchesProvider = FutureProvider.family<Set<String>, String>((
  ref,
  query,
) async {
  if (query.trim().isEmpty) return const {};
  final repo = await ref.watch(meetingRepositoryProvider.future);
  return repo.searchTranscripts(query);
});

/// Meetings swiped away in the list whose deletion is still undoable.
class PendingDeletes extends Notifier<Set<String>> {
  @override
  Set<String> build() => const {};

  void hide(String id) => state = {...state, id};

  void restore(String id) => state = {...state}..remove(id);
}

final pendingDeletesProvider = NotifierProvider<PendingDeletes, Set<String>>(
  PendingDeletes.new,
);

class MeetingDetail {
  const MeetingDetail({required this.meeting, required this.segments});

  final Meeting meeting;
  final List<Segment> segments;
}

final meetingDetailProvider = FutureProvider.family<MeetingDetail?, String>((
  ref,
  meetingId,
) async {
  ref.watch(uploadQueueProvider.select((state) => state.tick));
  final repo = await ref.watch(meetingRepositoryProvider.future);
  final meeting = await repo.byId(meetingId);
  if (meeting == null) return null;
  return MeetingDetail(
    meeting: meeting,
    segments: await repo.segments(meetingId),
  );
});

class SpeakerAnalysisState {
  const SpeakerAnalysisState({this.running = false});
  final bool running;
}

/// Identifies the people of every finished recording before it is sent: new
/// meetings start "pending", and a meeting left mid-analysis by a closed app
/// is picked up again. Runs one meeting at a time and never while a recording
/// is being captured.
class SpeakerAnalysisController extends Notifier<SpeakerAnalysisState> {
  bool _running = false;
  bool _again = false;
  bool _paused = false;

  @override
  SpeakerAnalysisState build() {
    // Turning detection off releases waiting meetings right away instead of
    // on the next recording or app start.
    ref.listen(speakerDiarizationEnabledProvider, (previous, next) {
      if (next.value == false) Future.microtask(kick);
    });
    Future.microtask(kick);
    return const SpeakerAnalysisState();
  }

  Future<void> kick() async {
    if (ref.read(recorderControllerProvider.notifier).isCapturing) {
      // Do not compete with live transcription; the end of the recording
      // kicks again.
      _again = true;
      return;
    }
    _paused = false;
    if (_running) {
      // A meeting finished while another was being analysed: run one more pass
      // instead of dropping it until the app restarts.
      _again = true;
      return;
    }
    _running = true;
    state = const SpeakerAnalysisState(running: true);
    try {
      do {
        _again = false;
        final repo = await ref.read(meetingRepositoryProvider.future);
        if (!await ref.read(speakerDiarizationEnabledProvider.future)) {
          // Detection is off: nothing waits for it, so meetings are released
          // to the upload queue instead of staying "pending" forever.
          for (final meeting in await repo.speakerAnalysisPending()) {
            await repo.setSpeakersState(meeting.id, 'skipped');
          }
          ref.invalidate(meetingsProvider);
          break;
        }
        // Re-read every pass: meetings that finished meanwhile are included.
        for (final meeting in await repo.speakerAnalysisPending()) {
          if (_paused ||
              ref.read(recorderControllerProvider.notifier).isCapturing) {
            break;
          }
          final outcome = await ref
              .read(meetingActionsProvider(meeting.id))
              .runPreciseProcessing();
          if (outcome.status == PreciseStatus.busy && _paused) break;
        }
      } while (_again &&
          !_paused &&
          !ref.read(recorderControllerProvider.notifier).isCapturing);
    } catch (_) {
      // Retried on the next kick (next recording or app start).
    } finally {
      _running = false;
      if (ref.mounted) state = const SpeakerAnalysisState();
    }
    ref.read(uploadQueueProvider.notifier).kick();
  }

  /// Stops scheduling new speaker analysis before a recording starts. The job
  /// already inside sherpa-onnx is allowed to finish: killing its isolate from
  /// the native progress callback crashes the Dart VM. It is picked up again
  /// when the recording ends (the recorder calls [kick]).
  void pauseForRecording() {
    _paused = true;
    _again = true;
  }
}

final speakerAnalysisProvider =
    NotifierProvider<SpeakerAnalysisController, SpeakerAnalysisState>(
      SpeakerAnalysisController.new,
    );
