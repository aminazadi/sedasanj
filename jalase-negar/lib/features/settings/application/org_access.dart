import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/platform/connection_store.dart';
import '../../../core/platform/platform_config.dart';
import '../../meetings/data/meeting.dart';
import 'connection_controller.dart';

/// Which connection the settings' «اتصال به سازمان» tab is dealing with.
enum OrgAccessKind {
  /// Nothing is connected at all.
  none,

  /// A phone-number account is signed in and no organization is linked.
  personalOnly,

  /// A phone-number account is signed in and an organization is linked to it.
  personalLinked,

  /// The device is connected to an organization only, with no personal sign-in.
  orgOnly,
}

/// Everything the organization tab shows for one of the four states.
class OrgAccess {
  const OrgAccess({
    required this.kind,
    required this.sendToOrg,
    this.personal,
    this.link,
    this.orgName,
  });

  final OrgAccessKind kind;

  /// Whether new meetings go to the organization (the tab's switch).
  final bool sendToOrg;

  /// The signed-in personal account, when there is one.
  final PlatformConnection? personal;

  /// The linked organization of a personal account (state 2), if any.
  final OrgLink? link;

  /// The organization's name in organization-only mode (state 3).
  final String? orgName;
}

/// The current state of the organization tab.
final orgAccessProvider = FutureProvider<OrgAccess>((ref) async {
  final connection = (await ref.watch(
    connectionControllerProvider.future,
  )).connection;
  final store = await ref.watch(connectionStoreProvider.future);
  // Watched, not read: the tab's destination switch must flip the moment it is
  // toggled, and every controller path that changes the default workspace
  // invalidates [orgLinkProvider].
  final workspace = (await ref.watch(orgLinkProvider.future)).workspace;
  if (connection == null) {
    return const OrgAccess(kind: OrgAccessKind.none, sendToOrg: false);
  }
  if (!connection.personal) {
    return OrgAccess(
      kind: OrgAccessKind.orgOnly,
      sendToOrg: workspace == kWorkspaceOrg,
      orgName: connection.tenantName,
    );
  }
  final link = await store.loadOrg();
  return OrgAccess(
    kind: link == null
        ? OrgAccessKind.personalOnly
        : OrgAccessKind.personalLinked,
    sendToOrg: workspace == kWorkspaceOrg,
    personal: connection,
    link: link,
  );
});
