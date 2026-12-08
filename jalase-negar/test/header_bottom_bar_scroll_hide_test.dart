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

  testWidgets('navigation stays visible while scrolling settings', (tester) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final router = GoRouter(
      initialLocation: '/settings',
      routes: [
        ShellRoute(
          builder: (context, state, child) => ShellScreen(child: child),
          routes: [
            GoRoute(
              path: '/settings',
              builder: (context, state) => ListView.builder(
                itemCount: 60,
                itemBuilder: (context, i) =>
                    SizedBox(height: 48, child: Text('Row $i')),
              ),
            ),
          ],
        ),
      ],
    );
    addTearDown(router.dispose);
    await pump(tester, router);
    await tester.pump();
    final headerY = tester.getCenter(find.byType(DrawerButton)).dy;
    final recordY = tester.getCenter(find.bySemanticsLabel('ضبط جلسه')).dy;
    await tester.fling(find.byType(ListView), const Offset(0, -300), 1000);
    await tester.pump(const Duration(milliseconds: 500));
    expect(tester.getCenter(find.byType(DrawerButton)).dy, headerY);
    expect(tester.getCenter(find.bySemanticsLabel('ضبط جلسه')).dy, recordY);
    expect(find.text('تنظیمات').hitTestable(), findsWidgets);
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
