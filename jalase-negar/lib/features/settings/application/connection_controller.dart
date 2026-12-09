import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:package_info_plus/package_info_plus.dart';

import '../../../core/db/document_cache.dart';
import '../../../core/db/minutes_cache.dart';
import '../../../core/platform/api_client.dart';
import '../../../core/platform/connection_store.dart';
import '../../../core/platform/platform_config.dart';
import '../../../core/providers.dart';
import '../../meetings/application/meeting_providers.dart';
import '../../meetings/application/meeting_sync.dart';
import '../../meetings/data/meeting.dart';
import '../../people/application/people_providers.dart';
import '../../people/data/people_repository.dart';
import '../../plans/data/billing_models.dart';
import '../../plans/store_purchase_store.dart';
import '../../upload/upload_controller.dart';
import 'server_endpoint.dart';

/// The running app's version name, read from the installed package so it can
/// never drift from pubspec.yaml.
final appVersionProvider = FutureProvider<String>((ref) async {
  final info = await PackageInfo.fromPlatform();
  return info.version;
});

final connectionStoreProvider = FutureProvider<ConnectionStore>((ref) async {
  final db = await ref.watch(appDatabaseProvider.future);
  return ConnectionStore(db);
});

class ConnectionState {
  const ConnectionState({this.connection, this.busy = false, this.error});

  final PlatformConnection? connection;
  final bool busy;
  final String? error;
}

class ConnectionController extends AsyncNotifier<ConnectionState> {
  @override
  Future<ConnectionState> build() async {
    final store = await ref.watch(connectionStoreProvider.future);
    await store.preparePushBinding();
    return ConnectionState(connection: await store.load());
  }

  /// Accepts the raw JSON text of the QR code or config file.
  Future<void> connectFromText(String raw) async {
    final current = state.value ?? const ConnectionState();
    state = AsyncData(
      ConnectionState(connection: current.connection, busy: true),
    );
    try {
      final Object? decoded;
      try {
        decoded = jsonDecode(raw.trim());
      } on FormatException {
        throw const ConfigParseException(
          'متن واردشده JSON معتبر نیست؛ فایل یا QR را از پنل دوباره بگیرید.',
        );
      }
      final payload = parsePairingPayload(decoded);
      final store = await ref.read(connectionStoreProvider.future);
      final existing = await store.load();
      if (existing != null && existing.personal) {
        // A device pairing would overwrite the personal token and sign the
        // user out silently. The code links the organization to the account
        // instead (the tab does the same from its own buttons).
        if (normalizeServerUrl(payload.serverUrl) !=
            normalizeServerUrl(existing.serverUrl)) {
          state = AsyncData(
            ConnectionState(
              connection: existing,
              error:
                  'این کد برای سرور دیگری است؛ از پنل همین سرور کد جدید بگیرید.',
            ),
          );
          return;
        }
        final error = await linkOrganization(payload.pairingCode);
        state = AsyncData(ConnectionState(connection: existing, error: error));
        return;
      }
      final client = ApiClient(serverUrl: payload.serverUrl);
      final paired = await client.pair(
        pairingCode: payload.pairingCode,
        deviceLabel: _deviceLabel(),
        appVersion: await ref.read(appVersionProvider.future),
        platform: _serverPlatform(),
      );
      final info = await ApiClient(
        serverUrl: payload.serverUrl,
        token: paired.token,
      ).validate();
      final connection = PlatformConnection(
        serverUrl: payload.serverUrl,
        userName: info.userName.isEmpty ? paired.userName : info.userName,
        tenantName: info.tenantName.isEmpty
            ? paired.tenantName
            : info.tenantName,
        tokenPrefix: paired.tokenPrefix,
        accountId: info.tenantId,
        ownerId: info.userId,
      );
      await store.save(connection, paired.token);
      // An organization-only connection starts with its send switch on.
      if (!connection.personal) await store.setDefaultWorkspace(kWorkspaceOrg);
      state = AsyncData(ConnectionState(connection: connection));
      {
        final repo = await ref.read(meetingRepositoryProvider.future);
        // Only when the device had no account id yet: recordings made before
        // accounts were stored belong to whoever connects first.
        if ((current.connection?.accountId ?? '').isEmpty &&
            connection.accountId.isNotEmpty) {
          await repo.adoptLegacyMeetings(connection.accountId);
        }
        ref.invalidate(meetingsProvider);
      }
      ref.invalidate(orgLinkProvider);
      ref.read(uploadQueueProvider.notifier).kick();
    } on ConfigParseException catch (e) {
      state = AsyncData(
        ConnectionState(connection: current.connection, error: e.message),
      );
    } on ApiException catch (e) {
      state = AsyncData(
        ConnectionState(connection: current.connection, error: e.message),
      );
    } on Object catch (e, st) {
      debugPrint('JN-CONNECT: saving the connection failed: $e\n$st');
      // Never leave the screen on the loading mark (e.g. a keychain failure).
      state = AsyncData(
        ConnectionState(
          connection: current.connection,
          error:
              'ذخیرهٔ اتصال روی این دستگاه ناموفق بود؛ برنامه را ببندید و دوباره باز کنید، سپس دوباره امتحان کنید.',
        ),
      );
    }
  }

  /// Connects this device to an organization with its pairing code, without a
  /// personal account. Returns a Persian error, or null on success.
  Future<String?> connectOrganizationOnly({
    required String pairingCode,
    String? serverUrl,
  }) async {
    final configuredUrl = await ref.read(serverEndpointProvider.future);
    final String url = serverUrl ?? configuredUrl;
    try {
      final paired = await ApiClient(serverUrl: url).pair(
        pairingCode: pairingCode.trim(),
        deviceLabel: _deviceLabel(),
        appVersion: await ref.read(appVersionProvider.future),
        platform: _serverPlatform(),
      );
      final info = await ApiClient(
        serverUrl: url,
        token: paired.token,
      ).validate();
      final connection = PlatformConnection(
        serverUrl: url,
        userName: info.userName.isEmpty ? paired.userName : info.userName,
        tenantName: info.tenantName.isEmpty
            ? paired.tenantName
            : info.tenantName,
        tokenPrefix: paired.tokenPrefix,
        accountId: info.tenantId,
        ownerId: info.userId,
      );
      final store = await ref.read(connectionStoreProvider.future);
      final previous = await store.load();
      await store.save(connection, paired.token);
      // The switch of the organization tab starts on: new meetings go out.
      await store.setDefaultWorkspace(kWorkspaceOrg);
      state = AsyncData(ConnectionState(connection: connection));
      {
        final repo = await ref.read(meetingRepositoryProvider.future);
        // Same rule as a config-file pairing: recordings that predate account
        // ids belong to the account that connects first, not to a lost key.
        if ((previous?.accountId ?? '').isEmpty &&
            connection.accountId.isNotEmpty) {
          await repo.adoptLegacyMeetings(connection.accountId);
        }
        ref.invalidate(meetingsProvider);
      }
      ref.invalidate(orgLinkProvider);
      ref.read(uploadQueueProvider.notifier).kick();
      return null;
    } on ApiException catch (e) {
      return e.message;
    } on Object catch (e, st) {
      debugPrint('JN-CONNECT: organization-only connect failed: $e\n$st');
      return 'ذخیرهٔ اتصال روی این دستگاه ناموفق بود؛ برنامه را ببندید و دوباره باز کنید، سپس دوباره امتحان کنید.';
    }
  }

  /// Stores the device token of a phone-number (personal) sign-in. The upload
  /// queue then sends meetings with it exactly like a paired organization.
  Future<void> savePersonal({
    required String serverUrl,
    required PersonalLoginResult login,
  }) async {
    final connection = PlatformConnection(
      serverUrl: serverUrl,
      userName: login.userName,
      tenantName: 'حساب شخصی',
      tokenPrefix: login.tokenPrefix,
      personal: true,
      accountId: login.accountId,
    );
    final store = await ref.read(connectionStoreProvider.future);
    final previous = await store.load();
    final hadAccount = (previous?.accountId ?? '').isNotEmpty;
    // Signing in after an organization-only connection keeps that organization:
    // its device key moves to the linked-org slot and its meetings follow the
    // new personal account id, so the organization queue still sends them.
    if (previous != null &&
        !previous.personal &&
        previous.accountId.isNotEmpty &&
        previous.serverUrl == serverUrl) {
      await store.promotePairedOrgToLink(
        organization: previous.tenantName,
        userName: previous.userName,
        destination: previous.ownerId.isEmpty
            ? null
            : '${previous.accountId}:${previous.ownerId}',
      );
      final repo = await ref.read(meetingRepositoryProvider.future);
      await repo.reassignAccountId(
        from: previous.accountId,
        to: connection.accountId,
      );
    } else if (previous != null &&
        (previous.accountId != connection.accountId ||
            previous.serverUrl != serverUrl)) {
      await store.clearOrg();
    }
    await store.save(connection, login.token);
    state = AsyncData(ConnectionState(connection: connection));
    final repo = await ref.read(meetingRepositoryProvider.future);
    // Rows written before this version have no account; the first sign-in of a
    // personal account adopts them. An organization connection's rows are left
    // alone, so they can never be sent with a personal account's key.
    if ((previous == null || (!hadAccount && previous.personal)) &&
        connection.accountId.isNotEmpty) {
      await repo.adoptLegacyMeetings(connection.accountId);
    }
    ref.invalidate(meetingsProvider);
    ref.invalidate(orgLinkProvider);
    ref.read(uploadQueueProvider.notifier).kick();
  }

  /// How many meetings on this phone belong to the account that was signed in
  /// before [accountId] (or predate account ids). Used to ask before the new
  /// account takes over the device.
  Future<int> otherAccountMeetingCount(String accountId) async {
    final store = await ref.read(connectionStoreProvider.future);
    final previous = await store.load();
    if (previous == null ||
        previous.accountId.isEmpty ||
        previous.accountId == accountId) {
      return 0;
    }
    // An organization-only connection's meetings are not "the previous
    // account's": signing in keeps the organization (see [savePersonal]), so
    // offering to delete them would throw away a backlog the organization is
    // about to receive.
    if (!previous.personal && await store.loadOrg() == null) return 0;
    final repo = await ref.read(meetingRepositoryProvider.future);
    return (await repo.meetingsOfOtherAccounts(accountId)).length;
  }

  /// Whether this device is currently connected only to an organization. The
  /// people list is then keyed by the organization's account, and signing in
  /// with a phone number re-keys it, which clears the local people and their
  /// voiceprints (see [PeopleRepository.bindToAccount]).
  Future<bool> hasOrganizationOnlyConnection() async {
    final store = await ref.read(connectionStoreProvider.future);
    final connection = await store.load();
    final orgLink = await store.loadOrg();
    return connection != null && !connection.personal && orgLink == null;
  }

  /// How many people (and their voiceprints) on this phone belong to the
  /// organization-only connection and would be cleared by signing in.
  Future<int> organizationOnlyPeopleCount() async {
    if (!await hasOrganizationOnlyConnection()) return 0;
    final repo = await ref.read(peopleRepositoryProvider.future);
    return (await repo.people()).length;
  }

  /// Removes the previous account's meetings, their audio and channel files
  /// from this phone. The server copies are untouched.
  Future<void> discardOtherAccountMeetings(String accountId) async {
    final repo = await ref.read(meetingRepositoryProvider.future);
    final paths = await ref.read(appPathsProvider.future);
    for (final meeting in await repo.meetingsOfOtherAccounts(accountId)) {
      final chunks = paths.meetingChunksDir(meeting.id);
      if (await chunks.exists()) await chunks.delete(recursive: true);
      await repo.delete(
        meeting,
        extraFiles: [
          paths.multiChannelWavPath(meeting.id),
          for (var ch = 0; ch < meeting.channels; ch++)
            paths.channelWavPath(meeting.id, ch),
        ],
      );
    }
    ref.invalidate(meetingsProvider);
  }

  /// Links the signed-in personal account to a SedaSanj organization with the
  /// organization's pairing code. Returns a Persian error that names the next
  /// step, or null on success.
  Future<String?> linkOrganization(String pairingCode) async {
    final connection = state.value?.connection;
    final store = await ref.read(connectionStoreProvider.future);
    final token = await store.token();
    if (connection == null || !connection.personal || token == null) {
      return 'اتصال به سازمان فقط با حساب شخصی ممکن است؛ ابتدا با شمارهٔ موبایل وارد شوید.';
    }
    try {
      final result =
          await ApiClient(
            serverUrl: connection.serverUrl,
            token: token,
          ).linkOrganization(
            pairingCode: pairingCode.trim(),
            deviceLabel: _deviceLabel(),
            appVersion: await ref.read(appVersionProvider.future),
            platform: _serverPlatform(),
          );
      final current = await store.load();
      if (current?.accountId != connection.accountId ||
          current?.serverUrl != connection.serverUrl ||
          current?.tokenPrefix != connection.tokenPrefix) {
        return 'حساب تغییر کرده است؛ در حساب فعلی اتصال سازمان را دوباره برقرار کنید.';
      }
      await store.saveOrg(
        OrgLink(
          linkId: result.linkId,
          destination: result.destination,
          organization: result.organization,
          userName: result.userName,
        ),
        result.token,
      );
      ref.invalidate(orgLinkProvider);
      ref.read(uploadQueueProvider.notifier).kick();
      return null;
    } on ApiException catch (e) {
      return e.message;
    } on Object catch (e, st) {
      debugPrint('JN-LINK: saving the organization link failed: $e\n$st');
      return 'ذخیرهٔ اتصال سازمان روی این دستگاه ناموفق بود؛ دوباره امتحان کنید.';
    }
  }

  /// Forgets everything on this device after the server deleted the account.
  Future<void> forgetAfterDeletion() async {
    final store = await ref.read(connectionStoreProvider.future);
    // The person asked for deletion: remove the local meetings, transcripts,
    // cached documents and people too, not only the credentials.
    final db = await ref.read(appDatabaseProvider.future);
    if (!kIsWeb && Platform.isWindows) {
      final repo = await ref.read(meetingRepositoryProvider.future);
      for (final meeting in await repo.all()) {
        await repo.delete(meeting);
      }
    }
    await db.wipeUserData();
    final paths = await ref.read(appPathsProvider.future);
    for (final dir in [
      paths.recordingsDir,
      paths.chunksDir,
      paths.derivedDir,
    ]) {
      if (await dir.exists()) {
        await for (final entity in dir.list()) {
          await entity.delete(recursive: true);
        }
      }
    }
    // A purchase that was never confirmed belongs to the deleted account too.
    try {
      await SecurePendingPurchaseStore().clear();
    } on Object {
      // The keychain can refuse deletes on macOS; the token itself is gone.
    }
    await store.clear();
    ref.invalidate(orgLinkProvider);
    ref.invalidate(meetingsProvider);
    state = const AsyncData(ConnectionState());
  }

  /// Copies the chosen finished meetings into the linked organization.
  /// Returns a Persian message (success or the next step).
  Future<String> importMeetings(List<String> remoteMeetingIds) async {
    final connection = state.value?.connection;
    final store = await ref.read(connectionStoreProvider.future);
    final token = await store.token();
    final link = await store.loadOrg();
    if (connection == null || token == null || link == null) {
      return 'ابتدا به یک سازمان وصل شوید.';
    }
    try {
      final result = await ApiClient(
        serverUrl: connection.serverUrl,
        token: token,
      ).importToOrganization(link.linkId, remoteMeetingIds);
      for (final scope in ref.read(meetingSyncScopesProvider)) {
        if (scope.workspace == kWorkspaceOrg) {
          ref.invalidate(meetingSyncProvider(scope));
        }
      }
      return '${result.imported} جلسه به سازمان کپی شد'
          '${result.existing > 0 ? ' (${result.existing} جلسه از قبل آنجا بود)' : ''}.';
    } on ApiException catch (e) {
      return e.message;
    } on Object {
      return 'کپی انجام نشد؛ اینترنت را بررسی کنید و دوباره تلاش کنید.';
    }
  }

  /// Revokes the organization key (best effort) and forgets it on this device.
  /// Meetings keep their original destination until the user chooses another.
  Future<void> unlinkOrganization() async {
    final store = await ref.read(connectionStoreProvider.future);
    final link = await store.loadOrg();
    final connection = state.value?.connection;
    final token = await store.token();
    // An organization connected as a plain device pairing has no link row on
    // the server; calling unlink/import with its sentinel id would 404/422.
    if (link != null &&
        !ConnectionStore.isDeviceLink(link) &&
        connection != null &&
        token != null) {
      try {
        await ApiClient(
          serverUrl: connection.serverUrl,
          token: token,
        ).unlinkOrganization(link.linkId);
      } on Object catch (e) {
        debugPrint('JN-LINK: server unlink failed: $e');
      }
    }
    await store.clearOrg();
    ref.invalidate(orgLinkProvider);
    ref.invalidate(meetingsProvider);
  }

  Future<void> setDefaultWorkspace(String workspace) async {
    final store = await ref.read(connectionStoreProvider.future);
    await store.setDefaultWorkspace(workspace);
    ref.invalidate(orgLinkProvider);
  }

  /// The organization tab's send switch, in every connected state: on sends new
  /// meetings to the organization, off keeps them where the device can reach
  /// without it — the account's own workspace when a personal account is
  /// signed in, the phone itself ('local') when the organization *is* the
  /// account. Unsent meetings follow this explicit destination switch.
  Future<void> setOrgSendEnabled(bool enabled) async {
    final store = await ref.read(connectionStoreProvider.future);
    final connection = await store.load();
    final linked = await store.loadOrg() != null;
    final personal = connection?.personal ?? false;
    final String on;
    final String off;
    if (linked) {
      on = kWorkspaceOrg;
      off = kWorkspacePrimary;
    } else if (connection != null && !personal) {
      on = kWorkspaceOrg;
      off = kWorkspaceLocal;
    } else {
      // Nothing to send to yet: the switch only appears once an organization
      // is reachable.
      return;
    }
    final target = enabled ? on : off;
    await store.setDefaultWorkspace(target);
    ref.invalidate(orgLinkProvider);
    ref.invalidate(meetingsProvider);
    if (enabled) ref.read(uploadQueueProvider.notifier).kick();
  }

  /// The stand-alone sign-in knows every desktop platform (the pairing API does not).
  String loginPlatform() => Platform.operatingSystem;

  String deviceLabel() => _deviceLabel();

  /// Re-checks the stored token against the server.
  Future<void> recheck() async {
    final current = state.value;
    final connection = current?.connection;
    if (connection == null) return;
    final store = await ref.read(connectionStoreProvider.future);
    final token = await store.token();
    if (token == null) return;
    state = AsyncData(ConnectionState(connection: connection, busy: true));
    try {
      await ApiClient(serverUrl: connection.serverUrl, token: token).validate();
      state = AsyncData(ConnectionState(connection: connection));
    } on ApiException catch (e) {
      state = AsyncData(
        ConnectionState(connection: connection, error: e.message),
      );
    }
  }

  Future<void> disconnect() async {
    final store = await ref.read(connectionStoreProvider.future);
    if (await store.loadOrg() != null) await unlinkOrganization();
    final connection = state.value?.connection;
    if (connection != null && connection.personal) {
      // Best effort: a token that cannot be revoked now (offline) is still
      // forgotten on this device and can be revoked later from the account.
      final token = await store.token();
      if (token != null) {
        try {
          await ApiClient(
            serverUrl: connection.serverUrl,
            token: token,
          ).logout();
        } on Object catch (e) {
          debugPrint('JN-CONNECT: server logout failed: $e');
        }
      }
    }
    await store.clear();
    state = const AsyncData(ConnectionState());
  }

  String _deviceLabel() => 'Jalase-Negar (${Platform.operatingSystem})';
}

/// The linked organization and the workspace new meetings go to.
final orgLinkProvider = FutureProvider<({OrgLink? link, String workspace})>((
  ref,
) async {
  final store = await ref.watch(connectionStoreProvider.future);
  return (
    link: await store.loadOrg(),
    workspace: await store.defaultWorkspace(),
  );
});

final connectionControllerProvider =
    AsyncNotifierProvider<ConnectionController, ConnectionState>(
      ConnectionController.new,
    );

/// The panel API only accepts `android` or `ios` for `platform`
/// (`MeetingPairIn`), so desktop builds report `ios` until the server
/// accepts more values.
String _serverPlatform() => Platform.isAndroid ? 'android' : 'ios';

/// Minutes the server built for a meeting of a personal account.
final meetingMinutesProvider = FutureProvider.autoDispose
    .family<MinutesResult, String>((ref, remoteMeetingId) async {
      final db = MinutesCache(await ref.watch(appDatabaseProvider.future));
      // Try the signed-in path first so a fresh copy is cached.
      try {
        final connection = (await ref.watch(
          connectionControllerProvider.future,
        )).connection;
        final store = await ref.watch(connectionStoreProvider.future);
        final token = await store.token();
        if (connection == null) {
          throw const ApiException(
            message: 'ابتدا با شماره موبایل وارد شوید.',
            requiresReconnect: true,
          );
        }
        if (!connection.personal) {
          throw const ApiException(
            message: 'این جلسه به حساب شخصی نیاز دارد؛ با شماره موبایل وارد شوید.',
            requiresReconnect: true,
          );
        }
        if (token == null) {
          throw const ApiException(
            message: 'نشست حساب معتبر نیست؛ دوباره وارد حساب شوید.',
            requiresReconnect: true,
          );
        }
        final result = await ApiClient(
          serverUrl: connection.serverUrl,
          token: token,
        ).minutes(remoteMeetingId);
        await db.cacheMinutes(
          remoteMeetingId: remoteMeetingId,
          status: result.status,
          processing: result.processing,
          progressPct: result.progressPct,
          progressDetail: result.progressDetail,
          markdown: result.markdown,
          errorCode: result.errorCode,
        );
        return result;
      } catch (e) {
        final cached = await db.cachedMinutes(remoteMeetingId);
        if (cached != null) {
          return MinutesResult(
            status: cached['status'] as String? ?? 'complete',
            processing: (cached['processing'] as int? ?? 0) == 1,
            progressPct: (cached['progress_pct'] as int?) ?? 0,
            progressDetail: cached['progress_detail'] as String?,
            markdown: cached['markdown'] as String?,
            errorCode: cached['error_code'] as String?,
          );
        }
        rethrow;
      }
    });

/// Plan and remaining minutes of the signed-in personal account.
final personalProfileProvider = FutureProvider.autoDispose<PersonalProfile>((
  ref,
) async {
  final connection = (await ref.watch(
    connectionControllerProvider.future,
  )).connection;
  final token = await (await ref.watch(connectionStoreProvider.future)).token();
  if (connection == null || !connection.personal || token == null) {
    throw const ApiException(message: 'حساب شخصی متصل نیست.');
  }
  // A stalled request must end in an error (shown with a retry), not an endless "…".
  return ApiClient(
    serverUrl: connection.serverUrl,
    token: token,
  ).personalProfile().timeout(
    const Duration(seconds: 20),
    onTimeout: () => throw const ApiException(
      message:
          'اطلاعات حساب دریافت نشد. «بررسی اتصال» را بزنید و دوباره تلاش کنید.',
    ),
  );
});

/// An API client signed in as the personal account, for the documents features.
final personalClientProvider = FutureProvider.autoDispose<ApiClient>((
  ref,
) async {
  final connection = (await ref.watch(
    connectionControllerProvider.future,
  )).connection;
  final token = await (await ref.watch(connectionStoreProvider.future)).token();
  if (connection == null) {
    throw const ApiException(
      message: 'ابتدا با شماره موبایل وارد شوید.',
      requiresReconnect: true,
    );
  }
  if (!connection.personal) {
    throw const ApiException(
      message: 'این جلسه به حساب شخصی نیاز دارد؛ با شماره موبایل وارد شوید.',
      requiresReconnect: true,
    );
  }
  if (token == null) {
    throw const ApiException(
      message: 'نشست حساب معتبر نیست؛ دوباره وارد حساب شوید.',
      requiresReconnect: true,
    );
  }
  return ApiClient(serverUrl: connection.serverUrl, token: token);
});

/// An API client signed in with the linked organization's device key. The
/// organization's meetings, minutes and documents live in its own tenant, so
/// they must be read with this key and never with the personal one.
final orgClientProvider = FutureProvider.autoDispose<ApiClient>((ref) async {
  final connection = (await ref.watch(
    connectionControllerProvider.future,
  )).connection;
  final store = await ref.watch(connectionStoreProvider.future);
  ref.watch(orgLinkProvider);
  final credential = connection == null
      ? null
      : await store.workspaceCredential(connection, kWorkspaceOrg);
  if (connection == null || credential == null) {
    throw const ApiException(
      message:
          'اتصال به سازمان برقرار نیست؛ از «تنظیمات» دوباره به سازمان متصل شوید.',
      requiresReconnect: true,
    );
  }
  return ApiClient(serverUrl: connection.serverUrl, token: credential.token);
});

/// The client that owns a meeting of [workspace]: the personal account for
/// its own meetings, the organization key for meetings sent there.
final workspaceClientProvider = FutureProvider.autoDispose
    .family<ApiClient, String>((ref, workspace) async {
      if (workspace == kWorkspaceOrg) {
        return ref.watch(orgClientProvider.future);
      }
      return ref.watch(personalClientProvider.future);
    });

final orgMeetingMinutesProvider = FutureProvider.autoDispose
    .family<MinutesResult, String>((ref, remoteMeetingId) async {
      final db = MinutesCache(await ref.watch(appDatabaseProvider.future));
      try {
        final result = await (await ref.watch(
          orgClientProvider.future,
        )).minutes(remoteMeetingId);
        await db.cacheMinutes(
          remoteMeetingId: remoteMeetingId,
          status: result.status,
          processing: result.processing,
          progressPct: result.progressPct,
          progressDetail: result.progressDetail,
          markdown: result.markdown,
          errorCode: result.errorCode,
        );
        return result;
      } catch (e) {
        final cached = await db.cachedMinutes(remoteMeetingId);
        if (cached != null) {
          return MinutesResult(
            status: cached['status'] as String? ?? 'complete',
            processing: (cached['processing'] as int? ?? 0) == 1,
            progressPct: (cached['progress_pct'] as int?) ?? 0,
            progressDetail: cached['progress_detail'] as String?,
            markdown: cached['markdown'] as String?,
            errorCode: cached['error_code'] as String?,
          );
        }
        rethrow;
      }
    });

Future<List<DocumentInfo>> _documentsFor(
  Ref ref,
  String workspace,
  String remoteMeetingId,
) async {
  final db = DocumentCache(await ref.watch(appDatabaseProvider.future));
  try {
    final client = await ref.watch(workspaceClientProvider(workspace).future);
    final docs = await client.listDocuments(remoteMeetingId);
    for (final d in docs) {
      final old = await db.cachedDocument(d.id);
      await db.cacheDocument(
        documentId: d.id,
        remoteMeetingId: remoteMeetingId,
        outputType: d.outputType,
        status: d.status,
        progressPct: d.progressPct,
        selectedVersion: d.selectedVersion,
        // Keep the text of a version already downloaded.
        markdown: old?['selected_version'] == d.selectedVersion
            ? (old?['markdown'] as String?)
            : null,
      );
    }
    return docs;
  } on Object catch (e) {
    final rows = await db.cachedDocuments(remoteMeetingId);
    if (rows.isEmpty || !_isOffline(e)) rethrow;
    return [for (final r in rows) _cachedInfo(r)];
  }
}

final meetingDocumentsProvider = FutureProvider.autoDispose
    .family<List<DocumentInfo>, String>((ref, remoteMeetingId) async {
      return _documentsFor(ref, kWorkspacePrimary, remoteMeetingId);
    });

final orgMeetingDocumentsProvider = FutureProvider.autoDispose
    .family<List<DocumentInfo>, String>((ref, remoteMeetingId) async {
      return _documentsFor(ref, kWorkspaceOrg, remoteMeetingId);
    });

/// An error that only means "no connection right now" (not a refusal by the
/// server), so a cached copy may be shown instead.
bool _isOffline(Object e) =>
    e is! ApiException ||
    (!e.requiresReconnect && (e.statusCode == null || e.statusCode! >= 500));

final documentDetailProvider = FutureProvider.autoDispose
    .family<DocumentDetail, String>((ref, documentId) async {
      return _documentDetailFor(ref, kWorkspacePrimary, documentId);
    });

final orgDocumentDetailProvider = FutureProvider.autoDispose
    .family<DocumentDetail, String>((ref, documentId) async {
      return _documentDetailFor(ref, kWorkspaceOrg, documentId);
    });

Future<DocumentDetail> _documentDetailFor(
  Ref ref,
  String workspace,
  String documentId,
) async {
  final db = DocumentCache(await ref.watch(appDatabaseProvider.future));
  try {
    final client = await ref.watch(workspaceClientProvider(workspace).future);
    final detail = await client.getDocument(documentId);
    final old = await db.cachedDocument(documentId);
    await db.cacheDocument(
      documentId: documentId,
      remoteMeetingId: old?['remote_meeting_id'] as String?,
      outputType: detail.info.outputType,
      status: detail.info.status,
      progressPct: detail.info.progressPct,
      selectedVersion: detail.info.selectedVersion,
      markdown: detail.markdown,
    );
    return detail;
  } on Object catch (e) {
    final cached = await db.cachedDocument(documentId);
    if (cached == null || !_isOffline(e)) rethrow;
    return _cachedDetail(cached);
  }
}

DocumentDetail _cachedDetail(Map<String, Object?> row) => DocumentDetail(
  info: _cachedInfo(row),
  markdown: row['markdown'] as String?,
);

DocumentInfo _cachedInfo(Map<String, Object?> row) => DocumentInfo(
  id: row['document_id'] as String,
  outputType: row['output_type'] as String,
  status: row['status'] as String,
  progressPct: (row['progress_pct'] as int?) ?? 0,
  selectedVersion: row['selected_version'] as int?,
);

/// Hours left, plans and token packs of the personal account.
final usageProvider = FutureProvider.autoDispose<UsageInfo>((ref) async {
  return (await ref.watch(personalClientProvider.future)).usage();
});

final progressProvider = FutureProvider.autoDispose<ProgressInfo>((ref) async {
  return (await ref.watch(personalClientProvider.future)).progress();
});

final inviteProvider = FutureProvider.autoDispose<InviteInfo>((ref) async {
  return (await ref.watch(personalClientProvider.future)).invite();
});
