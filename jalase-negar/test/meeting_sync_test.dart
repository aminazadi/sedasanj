import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/legacy.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/platform/api_client.dart';
import 'package:jalase_negar/core/platform/platform_config.dart';
import 'package:jalase_negar/features/meetings/application/meeting_providers.dart';
import 'package:jalase_negar/features/meetings/application/meeting_sync.dart';
import 'package:jalase_negar/features/meetings/data/meeting.dart';

const personal = PlatformConnection(
  serverUrl: 'https://example.test',
  userName: '',
  tenantName: '',
  tokenPrefix: '',
  personal: true,
  accountId: 'owner',
);
const primary = (
  connection: personal,
  workspace: kWorkspacePrimary,
  linkId: null as String?,
  linkDestination: null as String?,
);
const organization = (
  connection: personal,
  workspace: kWorkspaceOrg,
  linkId: 'link' as String?,
  linkDestination: 'org-owner' as String?,
);

Map<String, dynamic> item(int id, {String status = 'complete'}) => {
  'id': 'remote-$id',
  'client_meeting_id': 'local-$id',
  'title': id == 100 ? null : 'Meeting $id',
  'started_at': '2026-12-08T10:00:00Z',
  'duration_ms': 100,
  'status': status,
};

void main() {
  test(
    'reads every page and keeps the previous catalog on a partial failure',
    () async {
      final requested = <int>[];
      var fail = false;
      final dio = Dio()
        ..interceptors.add(
          InterceptorsWrapper(
            onRequest: (options, handler) {
              expect(options.path, '/v1/jalase-negar/meetings');
              final page = options.queryParameters['page'] as int;
              requested.add(page);
              handler.resolve(
                Response(
                  requestOptions: options,
                  data: {
                    'total': 101,
                    'items': page == 1
                        ? [
                            for (var index = 0; index < 100; index++)
                              item(index),
                          ]
                        : fail
                        ? []
                        : [item(100)],
                  },
                ),
              );
            },
          ),
        );
      final container = ProviderContainer.test(
        overrides: [
          meetingSyncApiProvider.overrideWith(
            (ref) =>
                (scope) async => (
                  api: ApiClient(serverUrl: '', dio: dio),
                  destination: 'personal',
                ),
          ),
        ],
      );
      final provider = meetingSyncProvider(primary);
      final listener = container.listen(provider, (_, _) {});
      expect((await container.read(provider.future)).length, 101);
      expect(requested, [1, 2]);
      fail = true;
      container.invalidate(provider);
      await expectLater(container.read(provider.future), throwsStateError);
      expect(listener.read().hasError, isTrue);
      expect(listener.read().value?.length, 101);
    },
  );

  test(
    'merges by workspace and client ID without replacing local recordings',
    () async {
      final selected = StateProvider<List<MeetingSyncScope>>(
        (ref) => [primary, organization],
      );
      final local = Meeting(
        id: 'local-0',
        title: 'Edited locally',
        createdAt: DateTime(2026, 12, 8),
        duration: const Duration(seconds: 1),
        audioPath: '/device/recording.wav',
        sampleRate: 16000,
        channels: 1,
        status: MeetingStatus.processing,
        accountId: 'owner',
        destination: 'personal',
      );
      final container = ProviderContainer.test(
        overrides: [
          meetingsProvider.overrideWith((ref) => [local]),
          meetingSyncScopesProvider.overrideWith((ref) => ref.watch(selected)),
          meetingSyncProvider(primary).overrideWith(
            (ref) => [
              SyncedMeeting(
                CloudMeeting.fromJson(item(0)),
                primary,
                'personal',
              ),
              SyncedMeeting(
                CloudMeeting.fromJson(item(1)),
                primary,
                'personal',
              ),
            ],
          ),
          meetingSyncProvider(organization).overrideWith(
            (ref) => [
              SyncedMeeting(
                CloudMeeting.fromJson(item(0)),
                organization,
                'org',
              ),
            ],
          ),
        ],
      );
      final listener = container.listen(visibleMeetingsProvider, (_, _) {});
      await container.read(meetingsProvider.future);
      await container.read(meetingSyncProvider(primary).future);
      await container.read(meetingSyncProvider(organization).future);
      expect(listener.read().value, contains(same(local)));
      expect(
        listener.read().value!.map((meeting) => meeting.id),
        unorderedEquals([
          'local-0',
          'cloud-primary-remote-1',
          'cloud-org-remote-0',
        ]),
      );
      container.read(selected.notifier).state = [primary];
      expect(
        listener.read().value!.map((meeting) => meeting.id),
        unorderedEquals(['local-0', 'cloud-primary-remote-1']),
      );
      container.read(selected.notifier).state = [];
      expect(listener.read().value, [local]);
    },
  );
}
