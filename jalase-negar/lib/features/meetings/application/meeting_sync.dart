import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/legacy.dart';

import '../../../core/platform/api_client.dart';
import '../../../core/platform/platform_config.dart';
import '../../../core/utils/format.dart';
import '../../settings/application/connection_controller.dart';
import '../data/meeting.dart';

typedef MeetingSyncScope = ({
  PlatformConnection connection,
  String workspace,
  String? linkId,
  String? linkDestination,
});

const meetingSyncErrorCode = 'JN-MTG-0002';

final meetingSyncScopesProvider = Provider<List<MeetingSyncScope>>((ref) {
  final connection = ref.watch(
    connectionControllerProvider.select((state) => state.value?.connection),
  );
  if (connection == null) return const [];
  final org = connection.personal ? ref.watch(orgLinkProvider) : null;
  final link = org != null && !org.isLoading && !org.hasError
      ? org.value?.link
      : null;
  return [
    (
      connection: connection,
      workspace: connection.personal ? kWorkspacePrimary : kWorkspaceOrg,
      linkId: null,
      linkDestination: null,
    ),
    if (link != null)
      (
        connection: connection,
        workspace: kWorkspaceOrg,
        linkId: link.linkId,
        linkDestination: link.destination,
      ),
  ];
});

typedef MeetingSyncClient = ({ApiClient api, String destination});

/// Meetings loaded so far out of the workspace total, so the screen can merge
/// the progress of several workspaces into one bar.
typedef MeetingSyncProgress = ({int loaded, int total});

final meetingSyncApiProvider =
    Provider<Future<MeetingSyncClient> Function(MeetingSyncScope)>((ref) {
      return (scope) async {
        final store = await ref.read(connectionStoreProvider.future);
        final credential = await store.workspaceCredential(
          scope.connection,
          scope.workspace,
        );
        if (scope.linkId != null) {
          final link = await store.loadOrg();
          if (link?.linkId != scope.linkId ||
              link?.destination != scope.linkDestination) {
            throw StateError('Meeting sync connection changed');
          }
        }
        if (credential == null) {
          throw const ApiException(
            message: 'اتصال را دوباره برقرار کنید.',
            requiresReconnect: true,
          );
        }
        return (
          api: ApiClient(
            serverUrl: scope.connection.serverUrl,
            token: credential.token,
          ),
          destination: credential.destination,
        );
      };
    });

class SyncedMeeting {
  const SyncedMeeting(this.remote, this.scope, this.destination);

  final CloudMeeting remote;
  final MeetingSyncScope scope;
  final String destination;

  String get id => 'cloud-${scope.workspace}-${remote.id}';

  bool matchesLocal(Meeting meeting) =>
      meeting.accountId == scope.connection.accountId &&
      meeting.workspace == scope.workspace &&
      (meeting.sendOrigin == null ||
          meeting.sendOrigin == scope.connection.serverUrl) &&
      (meeting.destination == null || meeting.destination == destination) &&
      (meeting.remoteMeetingId == remote.id || meeting.id == remote.clientId);

  Meeting toMeeting() => Meeting(
    id: id,
    title: remote.title ?? 'جلسه ${formatJalaliDay(remote.startedAt)}',
    createdAt: remote.startedAt,
    duration: remote.duration,
    audioPath: '',
    sampleRate: 0,
    channels: 0,
    status: switch (remote.status) {
      'complete' => MeetingStatus.complete,
      'receiving' => MeetingStatus.uploaded,
      final status when status.startsWith('failed') => MeetingStatus.failed,
      _ => MeetingStatus.processing,
    },
    remoteMeetingId: remote.id,
    sendText: false,
    outputTypeCode: remote.outputTypeCode ?? kBuiltinOutputType,
    workspace: scope.workspace,
    accountId: scope.connection.accountId,
    destination: destination,
    sendOrigin: scope.connection.serverUrl,
  );
}

final meetingSyncProvider = FutureProvider.autoDispose
    .family<List<SyncedMeeting>, MeetingSyncScope>((ref, scope) async {
      final cancelToken = CancelToken();
      ref.onDispose(cancelToken.cancel);
      final progress = ref.read(meetingSyncProgressProvider(scope).notifier);
      final credential = await ref.watch(meetingSyncApiProvider)(scope);
      final meetings = <String, CloudMeeting>{};
      int? total;
      for (var page = 1; ; page++) {
        final result = await credential.api.meetingsPage(
          page,
          cancelToken: cancelToken,
        );
        total ??= result.total;
        final previous = meetings.length;
        for (final meeting in result.items) {
          meetings[meeting.id] = meeting;
        }
        // A changing offset window can shift rows across pages. Keep the last
        // complete snapshot if the response no longer describes a complete scan.
        if (total != result.total ||
            meetings.length - previous != result.items.length) {
          throw StateError('Meeting catalog changed during sync');
        }
        if (total > 0) {
          progress.state = (loaded: meetings.length, total: total);
        }
        if (meetings.length == result.total) break;
        if (result.items.isEmpty ||
            meetings.length > result.total ||
            page == 100000) {
          throw StateError('Incomplete meeting catalog');
        }
      }
      progress.state = (loaded: total, total: total);
      return [
        for (final meeting in meetings.values)
          if (meeting.status != 'canceled')
            SyncedMeeting(meeting, scope, credential.destination),
      ];
    }, retry: (_, _) => null);

final meetingSyncProgressProvider =
    StateProvider.family<MeetingSyncProgress?, MeetingSyncScope>(
      (ref, scope) => null,
    );

final cloudMeetingProvider = Provider.autoDispose
    .family<SyncedMeeting?, String>((ref, id) {
      for (final scope in ref.watch(meetingSyncScopesProvider)) {
        final meetings = ref.watch(meetingSyncProvider(scope)).value;
        final match = meetings
            ?.where((meeting) => meeting.id == id)
            .firstOrNull;
        if (match != null) return match;
      }
      return null;
    });

final cloudTranscriptProvider = FutureProvider.autoDispose
    .family<String, (MeetingSyncScope, String)>((ref, key) async {
      final cancelToken = CancelToken();
      ref.onDispose(cancelToken.cancel);
      final credential = await ref.watch(meetingSyncApiProvider)(key.$1);
      return credential.api.meetingTranscript(key.$2, cancelToken: cancelToken);
    }, retry: (_, _) => null);

class RemovedCloudMeetings extends Notifier<Set<String>> {
  @override
  Set<String> build() {
    ref.watch(
      connectionControllerProvider.select((state) => state.value?.connection),
    );
    return const {};
  }

  void hide(String id) => state = {...state, id};
}

final removedCloudMeetingsProvider =
    NotifierProvider<RemovedCloudMeetings, Set<String>>(
      RemovedCloudMeetings.new,
    );
