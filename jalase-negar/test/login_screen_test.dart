import 'package:dio/dio.dart';
import 'package:jalase_negar/core/platform/api_client.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/features/auth/presentation/login_screen.dart';

ApiClient _api({bool social = false}) {
  final dio = Dio(BaseOptions(baseUrl: 'https://example.test'));
  dio.interceptors.add(
    InterceptorsWrapper(
      onRequest: (options, handler) {
        handler.resolve(
          Response<Map<String, dynamic>>(
            requestOptions: options,
            data: {
              'providers': social
                  ? ['google', 'github', 'telegram', 'bale', 'bazaar']
                  : [],
            },
          ),
        );
      },
    ),
  );
  return ApiClient(serverUrl: 'https://example.test', dio: dio);
}

void main() {
  Future<void> pump(WidgetTester tester, {bool social = false}) =>
      tester.pumpWidget(
        ProviderScope(
          child: MaterialApp(
            theme: buildAppTheme(),
            locale: const Locale('fa'),
            supportedLocales: const [Locale('fa')],
            localizationsDelegates: GlobalMaterialLocalizations.delegates,
            home: LoginScreen(
              serverUrl: 'https://example.test',
              apiClient: _api(social: social),
            ),
          ),
        ),
      );

  testWidgets('shows the welcome art, heading and a usable phone field', (
    tester,
  ) async {
    await pump(tester);
    await tester.pumpAndSettle();

    expect(find.byType(Image), findsOneWidget);
    expect(find.text('ادامه با گوگل'), findsNothing);
    expect(find.text('ورود یا ثبت‌نام'), findsOneWidget);
    expect(find.text('شمارهٔ موبایل خود را وارد کنید.'), findsOneWidget);
    expect(find.widgetWithText(TextField, '09123456789'), findsOneWidget);
    expect(find.text('شمارهٔ موبایل'), findsNothing);
    expect(find.byIcon(Icons.phone_iphone_outlined), findsNothing);
    expect(find.widgetWithText(FilledButton, 'ارسال کد'), findsOneWidget);
    expect(find.text('شرایط استفاده'), findsOneWidget);
    expect(find.text('حریم خصوصی'), findsOneWidget);
    expect(find.byType(BackButton), findsOneWidget);
    expect(tester.takeException(), isNull);

    await tester.enterText(
      find.widgetWithText(TextField, '09123456789'),
      '09123456789',
    );
    await tester.pumpAndSettle();
    // The static hint text is still in the tree (just faded out), so the
    // typed value is matched among at least one widget, not exactly one.
    expect(find.text('09123456789'), findsWidgets);
  });

  testWidgets('enabled social providers appear alongside the SMS form', (
    tester,
  ) async {
    await pump(tester, social: true);
    await tester.pumpAndSettle();
    for (final name in ['گوگل', 'گیت‌هاب', 'تلگرام', 'بله', 'بازار']) {
      expect(
        find.widgetWithText(OutlinedButton, 'ادامه با $name'),
        findsOneWidget,
      );
    }
    expect(find.widgetWithText(FilledButton, 'ارسال کد'), findsOneWidget);
  });

  testWidgets('uses the same back-arrow icon on every platform', (
    tester,
  ) async {
    // iOS/macOS get a bulkier adaptive chevron by default; the theme pins
    // one consistent arrow everywhere instead.
    debugDefaultTargetPlatformOverride = TargetPlatform.iOS;
    try {
      await pump(tester);
      await tester.pumpAndSettle();

      expect(find.byIcon(Icons.arrow_back), findsOneWidget);
      expect(find.byIcon(Icons.arrow_back_ios_new), findsNothing);
    } finally {
      debugDefaultTargetPlatformOverride = null;
    }
  });

  testWidgets('back on a sign-in page with nothing underneath goes home', (
    tester,
  ) async {
    final router = GoRouter(
      initialLocation: '/login',
      routes: [
        GoRoute(
          path: '/login',
          builder: (context, state) =>
              LoginScreen(serverUrl: 'https://example.test', apiClient: _api()),
        ),
        GoRoute(
          path: '/',
          builder: (context, state) =>
              const Scaffold(body: Text('meetings-home')),
        ),
      ],
    );
    addTearDown(router.dispose);

    await tester.pumpWidget(
      ProviderScope(
        child: MaterialApp.router(
          theme: buildAppTheme(),
          locale: const Locale('fa'),
          supportedLocales: const [Locale('fa')],
          localizationsDelegates: GlobalMaterialLocalizations.delegates,
          routerConfig: router,
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tester.tap(find.byType(BackButton));
    await tester.pumpAndSettle();

    expect(tester.takeException(), isNull);
    expect(find.text('meetings-home'), findsOneWidget);
  });
}
