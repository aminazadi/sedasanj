import 'package:flutter/material.dart' hide ConnectionState;
import 'package:flutter/rendering.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/platform/api_client.dart';
import 'package:jalase_negar/core/platform/platform_config.dart';
import 'package:jalase_negar/features/account/application/account_providers.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/features/account/presentation/account_screen.dart';
import 'package:jalase_negar/features/plans/data/billing_models.dart';
import 'package:jalase_negar/features/settings/application/connection_controller.dart';

/// Signing in to a new account leaves it on the perpetual free plan. Its
/// subscription row carries a year-9999 end date, and the account hub used to
/// hand that straight to the Jalali formatter, which only computes Gregorian
/// years 560-3798 — so the balance card threw while it was building and the
/// whole account screen came up red. The server now sends no end date and
/// `perpetual: true`; this pins that the screen renders instead of throwing.
void main() {
  Widget host(SubscriptionInfo subscription) => ProviderScope(
    overrides: [
      connectionControllerProvider.overrideWith(_PersonalConnected.new),
      personalProfileProvider.overrideWith(
        (ref) async =>
            const PersonalProfile(remainingSeconds: 10800, displayName: 'سارا'),
      ),
      usageProvider.overrideWith(
        (ref) async => const UsageInfo(
          unlimited: false,
          planHours: 3,
          usedHours: 0,
          planRemainingHours: 3,
          bonusHours: 0,
          remainingHours: 3,
        ),
      ),
      subscriptionProvider.overrideWith((ref) async => subscription),
    ],
    child: MaterialApp(
      theme: buildAppTheme(),
      home: const Directionality(
        textDirection: TextDirection.rtl,
        child: Scaffold(body: AccountScreen()),
      ),
    ),
  );

  testWidgets('the free plan with no end date renders the balance card', (
    tester,
  ) async {
    await tester.pumpWidget(
      host(
        const SubscriptionInfo(
          status: 'active',
          planCode: 'jn_free',
          planName: 'جلسه‌نگار رایگان',
          perpetual: true,
        ),
      ),
    );
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 50));

    expect(tester.takeException(), isNull);
    expect(find.text('جلسه‌نگار رایگان'), findsOneWidget);
    expect(find.textContaining('تاریخ پایان ندارد'), findsOneWidget);
  });

  testWidgets('a paid term still shows its end date in Jalali', (tester) async {
    await tester.pumpWidget(
      host(
        SubscriptionInfo(
          status: 'active',
          planCode: 'jn_bronze',
          planName: 'جلسه‌نگار برنزی',
          periodEnd: DateTime.utc(2026, 12, 1),
          daysLeft: 12,
        ),
      ),
    );
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 50));

    expect(tester.takeException(), isNull);
    expect(find.textContaining('دورهٔ فعلی تا'), findsOneWidget);
  });

  testWidgets('the balance button fits on one line beside «رسیدها»', (
    tester,
  ) async {
    await tester.pumpWidget(
      host(
        SubscriptionInfo(
          status: 'active',
          planCode: 'jn_bronze',
          planName: 'جلسه‌نگار برنزی',
          periodEnd: DateTime.utc(2026, 12, 1),
          daysLeft: 12,
        ),
      ),
    );
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 50));

    // «تمدید و خرید ساعت» wrapped onto two lines in the half-width button;
    // the label is shortened so it stays on one.
    expect(find.text('تمدید و خرید'), findsOneWidget);
    final label = tester.renderObject<RenderParagraph>(
      find.text('تمدید و خرید'),
    );
    expect(
      label.getBoxesForSelection(
        TextSelection(baseOffset: 0, extentOffset: 12),
      ),
      hasLength(1),
    );
  });
}

class _PersonalConnected extends ConnectionController {
  @override
  Future<ConnectionState> build() async => const ConnectionState(
    connection: PlatformConnection(
      serverUrl: 'https://sedasanj.test',
      userName: 'کاربر',
      tenantName: '',
      tokenPrefix: 'jn_test',
      personal: true,
    ),
  );
}
