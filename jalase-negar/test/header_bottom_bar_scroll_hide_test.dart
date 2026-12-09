import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:jalase_negar/app/shell_screen.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/features/meetings/application/meeting_providers.dart';
import 'package:jalase_negar/features/people/application/people_providers.dart';
import 'package:jalase_negar/features/upload/upload_controller.dart';

void main() {
  Future<void> pump(WidgetTester tester, GoRouter router) {
    return tester.pumpWidget(
      ProviderScope(
        overrides: [
          uploadQueueProvider.overrideWith(_IdleUpload.new),
          speakerSyncProvider.overrideWith(_IdleSpeakerSync.new),
          speakerAnalysisProvider.overrideWith(_IdleAnalysis.new),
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
  }

  GoRouter shellRouter() => GoRouter(
    routes: [
      ShellRoute(
        builder: (context, state, child) => ShellScreen(child: child),
        routes: [
          GoRoute(
            path: '/',
            builder: (context, state) => ListView.builder(
              itemCount: 60,
              itemBuilder: (context, i) =>
                  SizedBox(height: 48, child: Text('Row $i')),
            ),
          ),
          GoRoute(
            path: '/people',
            builder: (context, state) => ListView.builder(
              itemCount: 60,
              itemBuilder: (context, i) =>
                  SizedBox(height: 48, child: Text('Person $i')),
            ),
          ),
        ],
      ),
    ],
  );

  void sizeScreen(WidgetTester tester) {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
  }

  testWidgets('a short scroll down hides the bars and scrolling back up '
      'restores them', (tester) async {
    sizeScreen(tester);
    final router = shellRouter();
    addTearDown(router.dispose);
    await pump(tester, router);
    await tester.pump();

    final restY = tester.getCenter(find.byType(DrawerButton)).dy;

    await tester.drag(find.byType(ListView), const Offset(0, -20));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));

    // Fully hidden: the header's own controls are clipped away.
    expect(
      tester.getRect(find.byType(DrawerButton)).bottom,
      lessThanOrEqualTo(0.5),
    );

    await tester.drag(find.byType(ListView), const Offset(0, 20));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));
    expect(tester.getCenter(find.byType(DrawerButton)).dy, restY);

    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('a fling still hides and shows the bars, even though most of '
      'its distance plays out as momentum after the finger lifts', (
    tester,
  ) async {
    sizeScreen(tester);
    final router = shellRouter();
    addTearDown(router.dispose);
    await pump(tester, router);
    await tester.pump();

    final restY = tester.getCenter(find.byType(DrawerButton)).dy;

    await tester.fling(find.byType(ListView), const Offset(0, -300), 1000);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));
    expect(
      tester.getRect(find.byType(DrawerButton)).bottom,
      lessThanOrEqualTo(0.5),
    );

    await tester.fling(find.byType(ListView), const Offset(0, 300), 1000);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));
    expect(tester.getCenter(find.byType(DrawerButton)).dy, restY);

    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('switching tabs while the bars are hidden brings them back', (
    tester,
  ) async {
    sizeScreen(tester);
    final router = shellRouter();
    addTearDown(router.dispose);
    await pump(tester, router);
    await tester.pump();

    final restY = tester.getCenter(find.byType(DrawerButton)).dy;

    await tester.drag(find.byType(ListView), const Offset(0, -20));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));
    expect(
      tester.getRect(find.byType(DrawerButton)).bottom,
      lessThanOrEqualTo(0.5),
    );

    // The regression that got the reaction removed: the hidden state used to
    // survive the tab change, leaving the next page without its bars.
    router.go('/people');
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));
    expect(tester.getCenter(find.byType(DrawerButton)).dy, restY);

    await tester.pumpWidget(const SizedBox());
  });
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
