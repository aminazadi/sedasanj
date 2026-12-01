import 'package:flutter/material.dart' hide ConnectionState;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/core/platform/api_client.dart';
import 'package:jalase_negar/core/platform/platform_config.dart';
import 'package:jalase_negar/features/account/application/account_providers.dart';
import 'package:jalase_negar/features/account/presentation/account_screen.dart';
import 'package:jalase_negar/features/account/presentation/badges_screen.dart';
import 'package:jalase_negar/features/plans/data/billing_models.dart';
import 'package:jalase_negar/features/settings/application/connection_controller.dart';

const _firstMeeting = BadgeInfo(
  code: 'first_meeting',
  title: 'اولین جلسه',
  description: 'اولین جلسه‌تان را ثبت کردید.',
  current: 1,
  threshold: 1,
  earned: true,
  rewardTokens: 5000,
);

const _fiveMeetings = BadgeInfo(
  code: 'five_meetings',
  title: 'پنج جلسه',
  description: 'پنج جلسه ثبت کرده‌اید.',
  current: 3,
  threshold: 5,
  earned: false,
  rewardTokens: 10000,
);

const _progress = ProgressInfo(
  xp: 12,
  level: 2,
  levelXp: 10,
  nextLevelXp: 25,
  streakWeeks: 2,
  badges: [_firstMeeting, _fiveMeetings],
  newlyEarned: [],
  giftLeftHours: 3,
  giftLimitHours: 5,
);

const _emptyProgress = ProgressInfo(
  xp: 0,
  level: 1,
  levelXp: 0,
  nextLevelXp: 25,
  streakWeeks: 0,
  badges: [_fiveMeetings],
  newlyEarned: [],
  giftLeftHours: 0,
  giftLimitHours: 0,
);

class _Controller extends ConnectionController {
  @override
  Future<ConnectionState> build() async => const ConnectionState(
    connection: PlatformConnection(
      serverUrl: 'https://example.test',
      userName: 'سارا',
      tenantName: 'حساب شخصی',
      tokenPrefix: 'jn_me',
      personal: true,
      accountId: 'personal-1',
    ),
  );
}

Widget _host(Widget body, {ProgressInfo progress = _progress}) => ProviderScope(
  overrides: [
    connectionControllerProvider.overrideWith(_Controller.new),
    personalProfileProvider.overrideWith(
      (ref) async => const PersonalProfile(remainingSeconds: 10800),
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
    subscriptionProvider.overrideWith(
      (ref) async => const SubscriptionInfo(
        status: 'active',
        planCode: 'jn_free',
        planName: 'جلسه‌نگار رایگان',
        perpetual: true,
      ),
    ),
    progressProvider.overrideWith((ref) async => progress),
  ],
  child: MaterialApp(
    theme: buildAppTheme(),
    home: Directionality(
      textDirection: TextDirection.rtl,
      child: Scaffold(body: body),
    ),
  ),
);

void main() {
  testWidgets('the account hub shows a minimal badge shelf', (tester) async {
    await tester.pumpWidget(_host(const AccountScreen()));
    await tester.pumpAndSettle();

    // One card, a level chip and the earned medallion — no badge descriptions
    // here; the details live on the badges page.
    expect(find.text('نشان‌ها'), findsOneWidget);
    expect(find.text('سطح ۲'), findsOneWidget);
    expect(find.text('۱ از ۲ نشان'), findsOneWidget);
    expect(find.text('همهٔ نشان‌ها'), findsOneWidget);
    expect(find.byType(BadgeMedallion), findsOneWidget);
    expect(find.text('اولین جلسه‌تان را ثبت کردید.'), findsNothing);
  });

  testWidgets('a person without badges is pointed at the next ones', (
    tester,
  ) async {
    await tester.pumpWidget(
      _host(const AccountScreen(), progress: _emptyProgress),
    );
    await tester.pumpAndSettle();
    expect(find.textContaining('هنوز نشانی نگرفته‌اید'), findsOneWidget);
    expect(find.byType(BadgeMedallion), findsNothing);
  });

  testWidgets('the badges page explains each badge and its progress', (
    tester,
  ) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [progressProvider.overrideWith((ref) async => _progress)],
        child: MaterialApp(
          theme: buildAppTheme(),
          home: const Directionality(
            textDirection: TextDirection.rtl,
            child: BadgesScreen(),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('اولین جلسه'), findsOneWidget);
    expect(find.text('پنج جلسه'), findsOneWidget);
    expect(find.text('گرفته‌شده'), findsOneWidget);
    // A locked badge shows how far along the person is, not just a lock.
    expect(find.text('۳ از ۵'), findsOneWidget);
    expect(find.text('هدیه: ۵۰۰۰ توکن'), findsOneWidget);
    expect(find.text('۲ هفتهٔ پیاپی دارای جلسه'), findsOneWidget);
  });
}
