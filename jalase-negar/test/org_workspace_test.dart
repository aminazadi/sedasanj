import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:dio/dio.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/db/app_database.dart';
import 'package:jalase_negar/core/platform/api_client.dart';
import 'package:jalase_negar/core/platform/connection_store.dart';
import 'package:jalase_negar/core/platform/platform_config.dart';
import 'package:jalase_negar/features/meetings/data/meeting.dart';
import 'package:jalase_negar/features/meetings/data/meeting_repository.dart';
import 'package:jalase_negar/features/upload/upload_queue.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

import 'upload_queue_test.dart' show FakeApi, FakeStore;

class _Adapter implements HttpClientAdapter {
  _Adapter(this.handler);
  final ResponseBody Function(RequestOptions) handler;
  @override
  void close({bool force = false}) {}
  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<List<int>>? requestStream,
    Future<void>? cancelFuture,
  ) async => handler(options);
}

Meeting _meeting(String id, String workspace) => Meeting(
  id: id,
  title: 'جلسه',
  createdAt: DateTime(2026),
  duration: const Duration(seconds: 3),
  audioPath: '/a.wav',
  sampleRate: 16000,
  channels: 1,
  status: MeetingStatus.transcribed,
  asrIdentity: 'live-model',
  workspace: workspace,
  destination: workspace == kWorkspaceOrg ? 'confirmed-org' : null,
);

void main() {
  // ConnectionStore writes its token through flutter_secure_storage, whose
  // method channel needs the binding even for the calls that end in an error.
  TestWidgetsFlutterBinding.ensureInitialized();

  test('each queue sends only the meetings of its own workspace', () async {
    final meetings = [_meeting('m1', 'primary'), _meeting('m2', 'org')];
    final store = FakeStore(
      meetings,
      {
        'm1': const [Segment(channel: 0, startMs: 0, endMs: 1000, text: 'الف')],
        'm2': const [Segment(channel: 0, startMs: 0, endMs: 1000, text: 'ب')],
      },
      {'m1': [], 'm2': []},
    );
    final orgApi = FakeApi();
    await UploadQueue(
      store: store,
      api: orgApi,
      workspace: kWorkspaceOrg,
      destination: 'confirmed-org',
      random: Random(1),
    ).processOnce();
    expect(orgApi.sentSegments!.map((s) => s.text), ['ب']);
    expect(
      store.meetings.firstWhere((m) => m.id == 'm1').status,
      MeetingStatus.transcribed,
      reason: 'the personal meeting must wait for the personal key',
    );
    expect(
      store.meetings.firstWhere((m) => m.id == 'm2').status,
      MeetingStatus.processing,
    );
  });

  test('with the organization switch off, nothing leaves the phone', () async {
    // Organization-only device whose switch is off: new recordings are kept in
    // 'local' workspace, and the org queue must not pick them up.
    final meetings = [_meeting('m1', kWorkspaceLocal)];
    final store = FakeStore(
      meetings,
      {
        'm1': const [Segment(channel: 0, startMs: 0, endMs: 1000, text: 'الف')],
      },
      {'m1': []},
    );
    final orgApi = FakeApi();
    final outcome = await UploadQueue(
      store: store,
      api: orgApi,
      workspace: kWorkspaceOrg,
      random: Random(1),
    ).processOnce();
    expect(orgApi.sentSegments, isNull, reason: 'no org request was made');
    expect(orgApi.createCalls, 0);
    expect(store.meetings.single.status, MeetingStatus.transcribed);
    expect(outcome.lastError, isNull);
  });

  test('linking posts the pairing code and keeps the key once', () async {
    final seen = <RequestOptions>[];
    final dio = Dio(BaseOptions(baseUrl: 'https://example.test'));
    dio.httpClientAdapter = _Adapter((o) {
      seen.add(o);
      if (o.method == 'DELETE') {
        return ResponseBody.fromString('', 204);
      }
      if (o.path.endsWith('/import')) {
        return ResponseBody.fromString(
          jsonEncode({
            'imported': [],
            'already_imported': ['r1'],
          }),
          200,
          headers: {
            Headers.contentTypeHeader: ['application/json'],
          },
        );
      }
      return ResponseBody.fromString(
        jsonEncode({
          'link_id': 'l1',
          'token': 'jn_org_token',
          'token_prefix': 'jn_org',
          'organization': 'سازمان نمونه',
          'user': 'علی',
        }),
        201,
        headers: {
          Headers.contentTypeHeader: ['application/json'],
        },
      );
    });
    final api = ApiClient(serverUrl: 'https://example.test', dio: dio);
    final result = await api.linkOrganization(
      pairingCode: 'ABCD1234',
      deviceLabel: 'Jalase-Negar',
      appVersion: '2.0.0',
      platform: 'android',
    );
    expect(result.linkId, 'l1');
    expect(result.organization, 'سازمان نمونه');
    expect(seen.single.path, '/v1/jalase-negar/link');
    expect(seen.single.data['pairing_code'], 'ABCD1234');
    final copied = await api.importToOrganization('l1', ['r1']);
    expect(seen.last.path, '/v1/jalase-negar/link/l1/import');
    expect(seen.last.data, {
      'meeting_ids': ['r1'],
    });
    expect(copied.imported, 0);
    expect(copied.existing, 1);
    await api.unlinkOrganization('l1');
    expect(seen.last.path, '/v1/jalase-negar/link/l1');
  });

  test(
    'the meetings table has a workspace column, defaulting to primary',
    () async {
      sqfliteFfiInit();
      final dir = Directory.systemTemp.createTempSync('v11');
      addTearDown(() => dir.deleteSync(recursive: true));
      final path = '${dir.path}/old.db';
      final fresh = await AppDatabase.open(path, factory: databaseFactoryFfi);
      await fresh.db.insert('meetings', {
        'id': 'm1',
        'title': 'جلسه',
        'created_at': 1,
        'duration_ms': 5000,
        'audio_path': '/a.wav',
        'sample_rate': 16000,
        'channels': 1,
        'status': 'recorded',
      });
      addTearDown(fresh.db.close);
      final repo = MeetingRepository(fresh);
      expect((await repo.meeting('m1'))!.workspace, kWorkspacePrimary);
      // Unlinking moves unsent meetings back to the own account.
      await fresh.db.update('meetings', {'workspace': 'org'});
      await repo.moveUnsentToWorkspace(kWorkspacePrimary);
      expect((await repo.meeting('m1'))!.workspace, kWorkspacePrimary);
    },
  );

  test('the default workspace is org only while a link exists', () async {
    sqfliteFfiInit();
    final dir = Directory.systemTemp.createTempSync('ws');
    addTearDown(() => dir.deleteSync(recursive: true));
    final db = await AppDatabase.open(
      '${dir.path}/a.db',
      factory: databaseFactoryFfi,
    );
    addTearDown(db.db.close);
    await db.setSetting('workspace_default', 'org');
    final store = ConnectionStore(db);
    expect(await store.defaultWorkspace(), kWorkspacePrimary);
    await db.setSetting('org_link_id', 'l1');
    expect(await store.defaultWorkspace(), kWorkspaceOrg);
  });

  test(
    'pending server deletions are limited to their owning account',
    () async {
      sqfliteFfiInit();
      final dir = Directory.systemTemp.createTempSync('delete-owner');
      addTearDown(() => dir.deleteSync(recursive: true));
      final db = await AppDatabase.open(
        '${dir.path}/a.db',
        factory: databaseFactoryFfi,
      );
      addTearDown(db.db.close);
      final repo = MeetingRepository(db);
      await repo.queueServerDelete('first', accountId: 'account-a');
      await repo.queueServerDelete('second', accountId: 'account-b');
      await db.db.insert('server_deletes', {
        'remote_meeting_id': 'legacy',
        'created_at': 0,
      });
      expect(await repo.pendingServerDeletes(accountId: 'account-a'), [
        'first',
      ]);
      expect(await repo.pendingServerDeletes(accountId: 'account-b'), [
        'second',
      ]);
      expect(await repo.pendingServerDeletes(), isEmpty);
    },
  );

  test(
    'organization-only mode sends to the org unless the switch is off',
    () async {
      sqfliteFfiInit();
      final dir = Directory.systemTemp.createTempSync('orgonly');
      addTearDown(() => dir.deleteSync(recursive: true));
      final db = await AppDatabase.open(
        '${dir.path}/a.db',
        factory: databaseFactoryFfi,
      );
      addTearDown(db.db.close);
      await db.setSetting('platform_server_url', 'https://example.test');
      await db.setSetting('platform_personal', '0');
      await db.setSetting('workspace_default', 'local');
      final store = ConnectionStore(db);
      // The organization tab's switch is off: the meeting stays on the phone.
      expect(await store.defaultWorkspace(), kWorkspaceLocal);
      expect(await store.orgAvailable(), isTrue);
      await store.setDefaultWorkspace(kWorkspaceOrg);
      expect(await store.defaultWorkspace(), kWorkspaceOrg);
    },
  );

  test(
    'signing in after an organization-only connection keeps the organization',
    () async {
      // ConnectionStore writes the token to the platform's secure storage.
      TestWidgetsFlutterBinding.ensureInitialized();
      const channel = MethodChannel(
        'plugins.it_nomads.com/flutter_secure_storage',
      );
      final written = <String, String>{};
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(channel, (call) async {
            final args = call.arguments as Map<Object?, Object?>;
            if (call.method == 'write') {
              written['${args['key']}'] = '${args['value']}';
            }
            if (call.method == 'read') return written['${args['key']}'];
            return null;
          });
      addTearDown(
        () => TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
            .setMockMethodCallHandler(channel, null),
      );
      sqfliteFfiInit();
      final dir = Directory.systemTemp.createTempSync('promote');
      addTearDown(() => dir.deleteSync(recursive: true));
      final db = await AppDatabase.open(
        '${dir.path}/a.db',
        factory: databaseFactoryFfi,
      );
      addTearDown(db.db.close);
      final store = ConnectionStore(db);
      await store.save(
        const PlatformConnection(
          serverUrl: 'https://example.test',
          userName: 'کاربر سازمان',
          tenantName: 'سازمان نمونه',
          tokenPrefix: 'jn_',
          accountId: 'org-tenant',
        ),
        'jn_device_secret',
      );

      await store.promotePairedOrgToLink(
        organization: 'سازمان نمونه',
        userName: 'کاربر سازمان',
      );

      // The device key moved to the linked-org slot; the link is marked as a
      // device pairing so the server-side unlink is skipped for it.
      expect(await store.orgToken(), 'jn_device_secret');
      final link = await store.loadOrg();
      expect(link!.organization, 'سازمان نمونه');
      expect(ConnectionStore.isDeviceLink(link), isTrue);
      expect(await store.defaultWorkspace(), kWorkspaceOrg);
    },
  );

  test('moving only the meetings of one workspace', () async {
    sqfliteFfiInit();
    final dir = Directory.systemTemp.createTempSync('move');
    addTearDown(() => dir.deleteSync(recursive: true));
    final db = await AppDatabase.open(
      '${dir.path}/a.db',
      factory: databaseFactoryFfi,
    );
    addTearDown(db.db.close);
    for (final (id, workspace) in [
      ('a', kWorkspaceOrg),
      ('b', kWorkspaceLocal),
    ]) {
      await db.db.insert('meetings', {
        'id': id,
        'title': 'جلسه',
        'created_at': 1,
        'duration_ms': 5000,
        'audio_path': '/a.wav',
        'sample_rate': 16000,
        'channels': 1,
        'status': 'transcribed',
        'workspace': workspace,
        'account_id': 'org-tenant',
      });
    }
    final repo = MeetingRepository(db);
    // Turning the organization tab's switch on moves only the 'local' ones.
    await repo.moveUnsentToWorkspace(kWorkspaceOrg, from: kWorkspaceLocal);
    expect((await repo.meeting('a'))!.workspace, kWorkspaceOrg);
    expect((await repo.meeting('b'))!.workspace, kWorkspaceOrg);
    // Signing in re-tags the organization connection's meetings with the new
    // personal account id, so the organization queue still sends them.
    await repo.reassignAccountId(from: 'org-tenant', to: 'personal-1');
    expect((await repo.meeting('a'))!.accountId, 'personal-1');
    expect((await repo.meeting('b'))!.accountId, 'personal-1');
  });

  test(
    'a linked organization keeps both keys: the personal and the organization '
    'account stay two different accounts',
    () async {
      TestWidgetsFlutterBinding.ensureInitialized();
      const channel = MethodChannel(
        'plugins.it_nomads.com/flutter_secure_storage',
      );
      final written = <String, String>{};
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(channel, (call) async {
            final args = call.arguments as Map<Object?, Object?>;
            if (call.method == 'write') {
              written['${args['key']}'] = '${args['value']}';
            }
            if (call.method == 'read') return written['${args['key']}'];
            if (call.method == 'delete') {
              written.remove('${args['key']}');
            }
            return null;
          });
      addTearDown(
        () => TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
            .setMockMethodCallHandler(channel, null),
      );
      sqfliteFfiInit();
      final dir = Directory.systemTemp.createTempSync('twokeys');
      addTearDown(() => dir.deleteSync(recursive: true));
      final db = await AppDatabase.open(
        '${dir.path}/a.db',
        factory: databaseFactoryFfi,
      );
      addTearDown(db.db.close);
      final store = ConnectionStore(db);
      await store.save(
        const PlatformConnection(
          serverUrl: 'https://example.test',
          userName: 'کاربر شخصی',
          tenantName: 'حساب شخصی',
          tokenPrefix: 'jn_personal',
          personal: true,
          accountId: 'personal-1',
        ),
        'jn_personal_secret',
      );
      await store.saveOrg(
        const OrgLink(
          linkId: 'l1',
          organization: 'سازمان نمونه',
          userName: 'کاربر شخصی',
        ),
        'jn_org_secret',
      );
      // Linking writes the organization key to its own slot; rewriting the
      // personal token must never reach it (and vice versa).
      expect(await store.token(), 'jn_personal_secret');
      expect(await store.orgToken(), 'jn_org_secret');
      final connection = await store.load();
      expect(connection!.personal, isTrue);
      expect(
        await store.workspaceToken(connection, kWorkspacePrimary),
        'jn_personal_secret',
      );
      expect(
        await store.workspaceToken(connection, kWorkspaceOrg),
        'jn_org_secret',
      );
      expect(await store.workspaceToken(connection, kWorkspaceLocal), isNull);
      expect(connection.userName, 'کاربر شخصی');
      expect((await store.loadOrg())!.organization, 'سازمان نمونه');
      // Unlinking drops only the organization slot.
      await store.clearOrg();
      expect(await store.orgToken(), isNull);
      expect(await store.workspaceToken(connection, kWorkspaceOrg), isNull);
      expect(await store.token(), 'jn_personal_secret');
    },
  );

  test('deleting the account sends the verified token to DELETE /me', () async {
    final seen = <RequestOptions>[];
    final dio = Dio(BaseOptions(baseUrl: 'https://example.test'));
    dio.httpClientAdapter = _Adapter((o) {
      seen.add(o);
      return ResponseBody.fromString('', 204);
    });
    await ApiClient(
      serverUrl: 'https://example.test',
      dio: dio,
    ).deleteAccount('v' * 40);
    expect(seen.single.method, 'DELETE');
    expect(seen.single.path, '/v1/jalase-negar/me');
    expect(seen.single.data, {'verified_token': 'v' * 40});
  });
}
