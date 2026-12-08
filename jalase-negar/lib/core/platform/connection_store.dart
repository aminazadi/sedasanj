import 'dart:convert';

import 'package:crypto/crypto.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:jalase_negar/core/platform/secure_storage.dart';

import '../db/app_database.dart';
import 'platform_config.dart';

const _kServerUrl = 'platform_server_url';
const _kUserName = 'platform_user_name';
const _kTenantName = 'platform_tenant_name';
const _kTokenPrefix = 'platform_token_prefix';
const _kTokenKey = 'platform_token';
const _kPersonal = 'platform_personal';
const _kAccountId = 'platform_account_id';
const _kOwnerId = 'platform_owner_id';
const _kPushBinding = 'platform_push_binding';
const _kOrgLinkId = 'org_link_id';
const _kOrgName = 'org_name';
const _kOrgUser = 'org_user';
const _kOrgDestination = 'org_destination';
const _kOrgTokenBinding = 'org_token_binding';
const _kOrgTokenKey = 'platform_org_token';
const _kWorkspaceDefault = 'workspace_default';

/// A SedaSanj organization linked to a personal account (its own device key).
class OrgLink {
  const OrgLink({
    required this.linkId,
    required this.organization,
    required this.userName,
    this.destination,
  });

  final String linkId;
  final String organization;
  final String userName;
  final String? destination;
}

/// The link id of an organization that was connected without a personal
/// account and later moved into the linked-org slot. The server has no
/// `JalaseAccountLink` row for it, so unlink/import must never be called.
const String kDeviceOrgLinkId = 'device';

/// Persists the SedaSanj connection: metadata in the app DB, the token only
/// in the platform secure storage (Keystore / Keychain).
class ConnectionStore {
  ConnectionStore(this._db, {FlutterSecureStorage? secure})
    : _secure = secure ?? appSecureStorage;

  final AppDatabase _db;
  final FlutterSecureStorage _secure;

  Future<PlatformConnection?> load() async {
    final url = await _db.getSetting(_kServerUrl);
    if (url == null) return null;
    return PlatformConnection(
      serverUrl: url,
      userName: await _db.getSetting(_kUserName) ?? '',
      tenantName: await _db.getSetting(_kTenantName) ?? '',
      tokenPrefix: await _db.getSetting(_kTokenPrefix) ?? '',
      personal: await _db.getSetting(_kPersonal) == '1',
      accountId: await _db.getSetting(_kAccountId) ?? '',
      ownerId: await _db.getSetting(_kOwnerId) ?? '',
    );
  }

  Future<String?> token() => _secure.read(key: _kTokenKey);

  /// Returns only the credential belonging to the requested workspace.
  Future<String?> workspaceToken(
    PlatformConnection connection,
    String workspace,
  ) async {
    return (await workspaceCredential(connection, workspace))?.token;
  }

  Future<({String token, String destination})?> workspaceCredential(
    PlatformConnection connection,
    String workspace,
  ) async {
    if (workspace == 'org' && connection.personal) {
      final link = await loadOrg();
      final secret = await orgToken();
      final binding = await _db.getSetting(_kOrgTokenBinding);
      final currentLink = await loadOrg();
      if (link == null ||
          secret == null ||
          currentLink?.linkId != link.linkId ||
          currentLink?.destination != link.destination ||
          (binding != null && binding != _fingerprint(secret)) ||
          (binding == null && await orgToken() != secret) ||
          !await _sameConnection(connection)) {
        return null;
      }
      return (
        token: secret,
        destination: _destination(
          connection.serverUrl,
          'org',
          link.destination ?? _fingerprint(secret),
        ),
      );
    }
    if (workspace != (connection.personal ? 'primary' : 'org')) return null;
    final secret = await token();
    if (secret == null ||
        connection.accountId.isEmpty ||
        connection.tokenPrefix.isEmpty ||
        !secret.startsWith(connection.tokenPrefix) ||
        !await _sameConnection(connection)) {
      return null;
    }
    final owner = connection.personal
        ? connection.accountId
        : connection.ownerId.isNotEmpty
        ? '${connection.accountId}:${connection.ownerId}'
        : _fingerprint(secret);
    return (
      token: secret,
      destination: _destination(connection.serverUrl, workspace, owner),
    );
  }

  Future<bool> _sameConnection(PlatformConnection connection) async {
    final current = await load();
    return current?.serverUrl == connection.serverUrl &&
        current?.accountId == connection.accountId &&
        current?.tokenPrefix == connection.tokenPrefix &&
        current?.personal == connection.personal &&
        current?.ownerId == connection.ownerId;
  }

  static String _fingerprint(String value) =>
      sha256.convert(utf8.encode(value)).toString();

  static String _destination(String origin, String workspace, String owner) =>
      _fingerprint(jsonEncode([origin, workspace, owner]));

  static String _binding(String origin, String token) =>
      '$origin\n${sha256.convert(utf8.encode(token))}';

  Future<void> preparePushBinding() async {
    final connection = await load();
    final secret = await token();
    if (connection == null ||
        connection.tokenPrefix.isEmpty ||
        secret == null ||
        !secret.startsWith(connection.tokenPrefix)) {
      return;
    }
    final binding = _binding(connection.serverUrl, secret);
    if (await _secure.read(key: _kPushBinding) != binding) {
      await _secure.write(key: _kPushBinding, value: binding);
    }
  }

  static Future<String?> pushToken(String origin) async {
    const storage = appSecureStorage;
    final secret = await storage.read(key: _kTokenKey);
    final binding = await storage.read(key: _kPushBinding);
    return secret != null && binding == _binding(origin, secret)
        ? secret
        : null;
  }

  Future<void> save(PlatformConnection connection, String token) async {
    // Best effort: the binding is checked against the token's hash when it is read, so a stale one
    // can never match the new token. On macOS without keychain entitlements the plugin's delete
    // fails with -34018 even for a key that does not exist, and that must not block signing in.
    await _deleteSecret(_kPushBinding);
    await _secure.write(key: _kTokenKey, value: token);
    await _db.setSetting(_kServerUrl, connection.serverUrl);
    await _db.setSetting(_kUserName, connection.userName);
    await _db.setSetting(_kTenantName, connection.tenantName);
    await _db.setSetting(_kTokenPrefix, connection.tokenPrefix);
    await _db.setSetting(_kPersonal, connection.personal ? '1' : '0');
    await _db.setSetting(_kAccountId, connection.accountId);
    await _db.setSetting(_kOwnerId, connection.ownerId);
    await _secure.write(
      key: _kPushBinding,
      value: _binding(connection.serverUrl, token),
    );
  }

  Future<OrgLink?> loadOrg() async {
    final id = await _db.getSetting(_kOrgLinkId);
    if (id == null) return null;
    return OrgLink(
      linkId: id,
      organization: await _db.getSetting(_kOrgName) ?? '',
      userName: await _db.getSetting(_kOrgUser) ?? '',
      destination: await _db.getSetting(_kOrgDestination),
    );
  }

  Future<String?> orgToken() => _secure.read(key: _kOrgTokenKey);

  Future<void> saveOrg(OrgLink link, String token) async {
    await _db.db.delete('settings', where: 'key = ?', whereArgs: [_kOrgLinkId]);
    await _db.setSetting(_kOrgTokenBinding, _fingerprint(token));
    await _db.setSetting(
      _kOrgDestination,
      link.destination ?? _fingerprint(token),
    );
    await _secure.write(key: _kOrgTokenKey, value: token);
    await _db.setSetting(_kOrgName, link.organization);
    await _db.setSetting(_kOrgUser, link.userName);
    await _db.setSetting(_kOrgLinkId, link.linkId);
  }

  Future<void> clearOrg() async {
    await _deleteSecret(_kOrgTokenKey);
    await _db.db.delete(
      'settings',
      where: 'key IN (?, ?, ?, ?, ?, ?)',
      whereArgs: [
        _kOrgLinkId,
        _kOrgName,
        _kOrgUser,
        _kWorkspaceDefault,
        _kOrgDestination,
        _kOrgTokenBinding,
      ],
    );
  }

  /// True when an organization is reachable: either linked to a personal
  /// account, or the whole connection is an organization's device key.
  Future<bool> orgAvailable() async {
    if (await _db.getSetting(_kOrgLinkId) != null) return true;
    return await _db.getSetting(_kPersonal) == '0' &&
        await _db.getSetting(_kServerUrl) != null;
  }

  /// Moves the organization device key of an organization-only connection into
  /// the linked-org slot, so signing in with a phone number later keeps the
  /// organization. The personal token is written over [_kTokenKey] afterwards.
  Future<void> promotePairedOrgToLink({
    required String organization,
    required String userName,
    String? destination,
  }) async {
    final token = await _secure.read(key: _kTokenKey);
    if (token == null) return;
    await saveOrg(
      OrgLink(
        linkId: kDeviceOrgLinkId,
        organization: organization,
        userName: userName,
        destination: destination,
      ),
      token,
    );
    await _db.setSetting(_kWorkspaceDefault, 'org');
  }

  /// A linked organization that was connected as a plain device pairing; the
  /// server has no link row, so server-side unlink/import must be skipped.
  static bool isDeviceLink(OrgLink? link) => link?.linkId == kDeviceOrgLinkId;

  /// Workspace new meetings are sent to:
  /// - personal account with a linked organization: 'org' when chosen, else 'primary';
  /// - organization-only connection: 'org' when the switch is on, else 'local'
  ///   (the meeting stays on the phone and is never uploaded);
  /// - no connection: always the own account.
  Future<String> defaultWorkspace() async {
    final linked = await _db.getSetting(_kOrgLinkId) != null;
    final personal = await _db.getSetting(_kPersonal) != '0';
    final setting = await _db.getSetting(_kWorkspaceDefault);
    if (linked) return setting == 'org' ? 'org' : 'primary';
    if (!personal && await _db.getSetting(_kServerUrl) != null) {
      return setting == 'local' ? 'local' : 'org';
    }
    return 'primary';
  }

  Future<void> setDefaultWorkspace(String workspace) =>
      _db.setSetting(_kWorkspaceDefault, workspace);

  /// Removing a token must never block disconnecting: when the platform keychain refuses
  /// (for example macOS error -34018 on an unsigned debug build), the connection data in the
  /// app database is still cleared, and the orphaned token is unreachable without it.
  Future<void> _deleteSecret(String key) async {
    try {
      await _secure.delete(key: key);
    } on Object {
      // Ignored on purpose, see above.
    }
  }

  Future<void> clear() async {
    // The primary token may be an organization's device key (organization-only
    // mode); removing the connection must not leave it behind in the keychain.
    // [clearOrg] also drops the workspace setting.
    await clearOrg();
    await _deleteSecret(_kTokenKey);
    await _deleteSecret(_kPushBinding);
    await _db.db.delete(
      'settings',
      where: 'key IN (?, ?, ?, ?, ?, ?, ?)',
      whereArgs: [
        _kServerUrl,
        _kUserName,
        _kTenantName,
        _kTokenPrefix,
        _kPersonal,
        _kAccountId,
        _kOwnerId,
      ],
    );
  }
}
