import 'package:flutter/material.dart' hide ConnectionState;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/app/widgets/ss_widgets.dart';
import 'package:jalase_negar/core/platform/connection_store.dart';
import 'package:jalase_negar/core/platform/platform_config.dart';
import 'package:jalase_negar/features/meetings/data/meeting.dart';
import 'package:jalase_negar/features/settings/application/connection_controller.dart';
import 'package:jalase_negar/features/settings/application/org_access.dart';
import 'package:jalase_negar/features/settings/presentation/org_link_card.dart';

class _Controller extends ConnectionController {
  _Controller(this.initial);

  final ConnectionState initial;

  @override
  Future<ConnectionState> build() async => initial;
}

class _SwitchSpy extends ConnectionController {
  _SwitchSpy(this.initial);

  final ConnectionState initial;
  final enabledCalls = <bool>[];

  @override
  Future<ConnectionState> build() async => initial;

  @override
  Future<void> setOrgOnlySendEnabled(bool enabled) async {
    enabledCalls.add(enabled);
  }

  @override
  Future<void> setDefaultWorkspace(String workspace) async {
    enabledCalls.add(workspace == kWorkspaceOrg);
  }
}

const _orgConnection = PlatformConnection(
  serverUrl: 'https://example.test',
  userName: 'کاربر سازمان',
  tenantName: 'سازمان نمونه',
  tokenPrefix: 'jn_org',
  accountId: 'org-tenant',
);

const _personalConnection = PlatformConnection(
  serverUrl: 'https://example.test',
  userName: 'کاربر شخصی',
  tenantName: 'حساب شخصی',
  tokenPrefix: 'jn_me',
  personal: true,
  accountId: 'personal-1',
);

Future<void> _pump(
  WidgetTester tester,
  OrgAccess access, {
  ConnectionController? controller,
  ({OrgLink? link, String workspace})? orgLink,
}) async {
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        connectionControllerProvider.overrideWith(
          () => controller ?? _Controller(ConnectionState(connection: null)),
        ),
        orgAccessProvider.overrideWith((ref) async => access),
        if (orgLink != null)
          orgLinkProvider.overrideWith((ref) async => orgLink),
      ],
      child: MaterialApp(
        theme: buildAppTheme(),
        home: const Directionality(
          textDirection: TextDirection.rtl,
          child: Scaffold(body: OrgTabBody()),
        ),
      ),
    ),
  );
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('a disconnected device is offered the three ways to connect', (
    tester,
  ) async {
    await _pump(
      tester,
      const OrgAccess(kind: OrgAccessKind.none, sendToOrg: false),
    );
    expect(find.text('کد اتصال'), findsWidgets);
    expect(find.text('اتصال به سازمان'), findsWidgets);
    expect(find.textContaining('بدون اتصال هم کار می‌کند'), findsOneWidget);
  });

  testWidgets('a personal account without an organization still offers the '
      'pairing code, but does not show a send switch', (tester) async {
    await _pump(
      tester,
      const OrgAccess(
        kind: OrgAccessKind.personalOnly,
        sendToOrg: false,
        personal: _personalConnection,
      ),
      controller: _Controller(
        const ConnectionState(connection: _personalConnection),
      ),
    );
    expect(find.text('حساب شخصی'), findsOneWidget);
    expect(find.text('کاربر شخصی'), findsOneWidget);
    expect(find.text('کد اتصال'), findsWidgets);
    // No organization is linked yet, so there is nowhere to send to.
    expect(find.byType(SsSwitchTile), findsNothing);
  });

  testWidgets('a linked organization shows the destination switch', (
    tester,
  ) async {
    await _pump(
      tester,
      const OrgAccess(
        kind: OrgAccessKind.personalLinked,
        sendToOrg: true,
        personal: _personalConnection,
        link: OrgLink(
          linkId: 'l1',
          organization: 'سازمان نمونه',
          userName: 'کاربر شخصی',
        ),
      ),
      controller: _Controller(
        const ConnectionState(connection: _personalConnection),
      ),
      orgLink: (
        link: const OrgLink(
          linkId: 'l1',
          organization: 'سازمان نمونه',
          userName: 'کاربر شخصی',
        ),
        workspace: kWorkspaceOrg,
      ),
    );
    expect(find.byType(SsSwitchTile), findsOneWidget);
    final toggle = tester.widget<SsSwitch>(find.byType(SsSwitch));
    expect(toggle.value, isTrue);
    expect(find.text('کپی جلسه‌های شخصی به سازمان'), findsOneWidget);
    expect(find.text('قطع اتصال از سازمان'), findsOneWidget);
  });

  testWidgets('an organization-only device owns the send switch', (
    tester,
  ) async {
    final spy = _SwitchSpy(const ConnectionState(connection: _orgConnection));
    await _pump(
      tester,
      const OrgAccess(
        kind: OrgAccessKind.orgOnly,
        sendToOrg: true,
        orgName: 'سازمان نمونه',
      ),
      controller: spy,
    );
    expect(find.text('سازمان نمونه'), findsOneWidget);
    expect(find.byType(SsSwitchTile), findsOneWidget);
    expect(tester.widget<SsSwitch>(find.byType(SsSwitch)).value, isTrue);
    expect(find.text('قطع اتصال سازمان'), findsOneWidget);

    // Turning it off keeps the meetings on this phone.
    await tester.tap(find.byType(SsSwitch));
    await tester.pumpAndSettle();
    expect(spy.enabledCalls, [false]);
  });

  testWidgets('a device-paired organization has nothing to copy', (
    tester,
  ) async {
    await _pump(
      tester,
      const OrgAccess(
        kind: OrgAccessKind.personalLinked,
        sendToOrg: false,
        personal: _personalConnection,
        link: OrgLink(
          linkId: kDeviceOrgLinkId,
          organization: 'سازمان نمونه',
          userName: 'کاربر سازمان',
        ),
      ),
      controller: _Controller(
        const ConnectionState(connection: _personalConnection),
      ),
      orgLink: (
        link: const OrgLink(
          linkId: kDeviceOrgLinkId,
          organization: 'سازمان نمونه',
          userName: 'کاربر سازمان',
        ),
        workspace: kWorkspacePrimary,
      ),
    );
    // The server has no link row for a plain device pairing, so the import
    // button would only ever fail; it is hidden.
    expect(find.text('کپی جلسه‌های شخصی به سازمان'), findsNothing);
    expect(find.text('قطع اتصال از سازمان'), findsOneWidget);
  });
}
