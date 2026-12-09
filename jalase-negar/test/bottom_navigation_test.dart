import 'dart:ui' show PointerDeviceKind;

import 'package:flutter/material.dart' hide ConnectionState;
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:jalase_negar/app/shell_screen.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/app/widgets/app_menu_drawer.dart';
import 'package:jalase_negar/app/widgets/brand_logo.dart';
import 'package:jalase_negar/app/widgets/ss_widgets.dart';
import 'package:jalase_negar/app/widgets/theme_reveal.dart';
import 'package:jalase_negar/core/platform/platform_config.dart';
import 'package:jalase_negar/features/account/presentation/signed_in_gate.dart';
import 'package:jalase_negar/features/meetings/application/meeting_providers.dart';
import 'package:jalase_negar/features/meetings/presentation/meetings_header.dart';
import 'package:jalase_negar/features/people/application/people_providers.dart';
import 'package:jalase_negar/features/settings/application/connection_controller.dart';
import 'package:jalase_negar/features/upload/upload_controller.dart';

void main() {
  for (final width in [320.0, 390.0]) {
    testWidgets('bottom bar and header shortcuts navigate on a $width pixel '
        'RTL screen', (tester) async {
      tester.view.physicalSize = Size(width, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      final router = GoRouter(
        routes: [
          ShellRoute(
            builder: (context, state, child) => ShellScreen(child: child),
            routes: [
              for (final path in [
                '/',
                '/people',
                '/settings',
                '/account',
                '/badges',
                '/documents',
              ])
                GoRoute(
                  path: path,
                  builder: (context, state) =>
                      Center(child: Text('Page $path')),
                ),
            ],
          ),
          GoRoute(
            path: '/people/new',
            builder: (context, state) => const Text('Action /people/new'),
          ),
          GoRoute(
            path: '/record',
            builder: (context, state) => const Text('Recording page'),
          ),
        ],
      );
      addTearDown(router.dispose);
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            uploadQueueProvider.overrideWith(_IdleUpload.new),
            speakerSyncProvider.overrideWith(_IdleSpeakerSync.new),
            speakerAnalysisProvider.overrideWith(_IdleAnalysis.new),
            connectionControllerProvider.overrideWith(_SignedIn.new),
          ],
          child: MaterialApp.router(
            routerConfig: router,
            theme: buildAppTheme(),
            locale: const Locale('fa'),
            supportedLocales: const [Locale('fa')],
            localizationsDelegates: GlobalMaterialLocalizations.delegates,
          ),
        ),
      );
      await tester.pump();
      // The hamburger keeps the app's standard (default) icon-button size,
      // pulled in from the edge by the same standard 16px gap the actions
      // side gets (SsAppBar's own leading wrapper, not titleSpacing — that
      // only trims the dead space between the button and the title, which
      // stays 0).
      final menuButtonRect = tester.getRect(find.byType(DrawerButton));
      expect(menuButtonRect.right, width - 16);
      // The meetings tab no longer carries the models shortcut; its header
      // now has a search and a filter icon button instead (no label, so no
      // SsAppBarAction).
      expect(find.byType(SsAppBarAction), findsNothing);
      expect(find.byType(MeetingsSearchButton), findsOneWidget);
      expect(find.byType(MeetingsFilterButton), findsOneWidget);
      expect(
        tester.getRect(find.byType(SsBrandLogo)).right,
        menuButtonRect.left,
      );
      // Opening search turns the whole header into the search field, then
      // closing it returns the header to normal.
      await tester.tap(find.byTooltip('جست‌وجو'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 500));
      expect(find.byType(DrawerButton), findsNothing);
      expect(find.byType(SsBrandLogo), findsNothing);
      expect(find.byType(TextField), findsOneWidget);
      await tester.tap(find.byTooltip('بستن جست‌وجو'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 500));
      expect(find.byType(TextField), findsNothing);
      expect(
        tester.getRect(find.byType(DrawerButton)).right,
        menuButtonRect.right,
      );
      // حساب and تنظیمات are no longer bottom destinations: they are header
      // shortcuts, and the bar now carries نشان‌ها and اسناد next to the two
      // original sections and the record action.
      for (final entry in {
        'افراد': '/people',
        'نشان‌ها': '/badges',
        'اسناد': '/documents',
        'جلسات': '/',
      }.entries) {
        expect(find.text(entry.key), findsOneWidget);
        await tester.tap(find.text(entry.key));
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 500));
        expect(router.routeInformationProvider.value.uri.path, entry.value);
        expect(find.text('Page ${entry.value}'), findsOneWidget);
        expect(tester.takeException(), isNull);
        if (entry.value == '/people') {
          expect(
            tester
                .getRect(
                  find.descendant(
                    of: find.byType(SsAppBar),
                    matching: find.text('افراد و صدا'),
                  ),
                )
                .right,
            menuButtonRect.left,
          );
          expect(find.byType(SsAppBarAction), findsOneWidget);
          // Same tap height as the standard (icon-only) AppBar button, not
          // a bespoke smaller one.
          expect(
            tester
                .getRect(
                  find.byWidgetPredicate((widget) => widget is TextButton),
                )
                .height,
            menuButtonRect.height,
          );
          // Plain icon+label, no outline border or filled background.
          final buttonStyle = tester
              .widget<TextButton>(
                find.descendant(
                  of: find.byType(SsAppBarAction),
                  matching: find.byWidgetPredicate((w) => w is TextButton),
                ),
              )
              .style!;
          expect(buttonStyle.side?.resolve(const {}), isNull);
          expect(buttonStyle.backgroundColor?.resolve(const {}), isNull);
          await tester.tap(find.text('افزودن فرد'));
          await tester.pump();
          await tester.pump(const Duration(milliseconds: 500));
          expect(find.text('Action /people/new'), findsOneWidget);
          router.pop();
          await tester.pump();
          await tester.pump(const Duration(milliseconds: 500));
        }
      }
      // Both moved items are header actions, reachable from every shell page
      // (here: the meetings tab).
      for (final entry in {
        'حساب من': '/account',
        'تنظیمات': '/settings',
      }.entries) {
        await tester.tap(find.byTooltip(entry.key));
        await tester.pump();
        await tester.pump(const Duration(milliseconds: 500));
        expect(router.routeInformationProvider.value.uri.path, entry.value);
        expect(find.text('Page ${entry.value}'), findsOneWidget);
        expect(tester.takeException(), isNull);
      }
      await tester.tap(find.bySemanticsLabel('ضبط جلسه'));
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 500));
      expect(find.text('Recording page'), findsOneWidget);
      await tester.pumpWidget(const SizedBox());
    });
  }

  testWidgets('the side menu opens from the hamburger button or an edge '
      'swipe, and offers to share the app', (tester) async {
    const width = 390.0;
    tester.view.physicalSize = const Size(width, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final router = GoRouter(
      routes: [
        ShellRoute(
          builder: (context, state, child) => ShellScreen(child: child),
          routes: [
            GoRoute(
              path: '/',
              builder: (context, state) => const Center(child: Text('Page /')),
            ),
            GoRoute(
              path: '/account',
              builder: (context, state) =>
                  const Center(child: Text('Page /account')),
            ),
          ],
        ),
      ],
    );
    addTearDown(router.dispose);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          uploadQueueProvider.overrideWith(_IdleUpload.new),
          speakerSyncProvider.overrideWith(_IdleSpeakerSync.new),
          speakerAnalysisProvider.overrideWith(_IdleAnalysis.new),
          connectionControllerProvider.overrideWith(_SignedIn.new),
        ],
        child: MaterialApp.router(
          routerConfig: router,
          theme: buildAppTheme(),
          builder: (context, child) => ThemeRevealHost(child: child!),
          locale: const Locale('fa'),
          supportedLocales: const [Locale('fa')],
          localizationsDelegates: GlobalMaterialLocalizations.delegates,
        ),
      ),
    );
    await tester.pump();

    router.go('/account');
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));

    // Not pumpAndSettle: the record button's pulse animation repeats
    // forever, so it never settles while ShellScreen is mounted.
    expect(find.byType(AppMenuDrawer), findsNothing);
    await tester.tap(find.byType(DrawerButton));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));
    expect(find.byType(AppMenuDrawer), findsOneWidget);
    expect(find.text('اشتراک‌گذاری اپ'), findsOneWidget);
    expect(find.byKey(const ValueKey('active-pill')), findsOneWidget);

    // Hovering inserts the sliding highlight above the (keyed) menu column;
    // this must not rebuild the column's inherited widgets in place.
    final mouse = await tester.createGesture(kind: PointerDeviceKind.mouse);
    addTearDown(mouse.removePointer);
    await mouse.addPointer(location: Offset.zero);
    await mouse.moveTo(tester.getCenter(find.text('کتابخانهٔ اسناد')));
    await tester.pump();
    await mouse.moveTo(tester.getCenter(find.text('راهنما')));
    await tester.pump(const Duration(milliseconds: 400));
    expect(tester.takeException(), isNull);

    await tester.tapAt(const Offset(20, 400));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));
    expect(find.byType(AppMenuDrawer), findsNothing);

    // The drawer's start edge is the screen's right edge in this RTL app, so
    // dragging leftward from near the right edge should also open it.
    await tester.dragFrom(const Offset(width - 2, 400), const Offset(-250, 0));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));
    expect(find.byType(AppMenuDrawer), findsOneWidget);
  });

  testWidgets('a visitor gets a sign-in card on the gated tabs instead of a '
      'broken page', (tester) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final router = GoRouter(
      routes: [
        ShellRoute(
          builder: (context, state, child) => ShellScreen(child: child),
          routes: [
            GoRoute(
              path: '/',
              builder: (context, state) => const Center(child: Text('Page /')),
            ),
            GoRoute(
              path: '/badges',
              builder: (context, state) => const SignedInGate(
                returnTo: '/badges',
                child: Center(child: Text('Badges content')),
              ),
            ),
          ],
        ),
        GoRoute(
          path: '/login',
          builder: (context, state) =>
              Text('Login ${state.uri.queryParameters['return']}'),
        ),
      ],
    );
    addTearDown(router.dispose);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          uploadQueueProvider.overrideWith(_IdleUpload.new),
          speakerSyncProvider.overrideWith(_IdleSpeakerSync.new),
          speakerAnalysisProvider.overrideWith(_IdleAnalysis.new),
          connectionControllerProvider.overrideWith(_SignedOut.new),
        ],
        child: MaterialApp.router(
          routerConfig: router,
          theme: buildAppTheme(),
          locale: const Locale('fa'),
          supportedLocales: const [Locale('fa')],
          localizationsDelegates: GlobalMaterialLocalizations.delegates,
        ),
      ),
    );
    await tester.pump();
    router.go('/badges');
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));
    expect(find.text('Badges content'), findsNothing);
    expect(find.text('حساب شخصی ندارید'), findsOneWidget);
    await tester.tap(find.text('ورود یا ثبت‌نام'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));
    expect(find.text('Login /badges'), findsOneWidget);
  });
}

/// These tests are about the tab bar and the header shortcuts, so they start
/// from the signed-in case; the visitor path on the gated tabs is covered
/// separately.
class _SignedIn extends ConnectionController {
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

class _SignedOut extends ConnectionController {
  @override
  Future<ConnectionState> build() async =>
      const ConnectionState(connection: null);
}

class _IdleAnalysis extends SpeakerAnalysisController {
  @override
  SpeakerAnalysisState build() => const SpeakerAnalysisState();
}

class _IdleUpload extends UploadController {
  @override
  UploadState build() => const UploadState();
}

class _IdleSpeakerSync extends SpeakerSyncController {
  @override
  SpeakerSyncState build() => const SpeakerSyncState();
}
