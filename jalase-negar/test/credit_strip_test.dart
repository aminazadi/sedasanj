import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:jalase_negar/app/shell_screen.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/core/models/model_catalog.dart';
import 'package:jalase_negar/core/platform/platform_config.dart';
import 'package:jalase_negar/features/account/application/account_providers.dart';
import 'package:jalase_negar/features/meetings/application/meeting_providers.dart';
import 'package:jalase_negar/features/meetings/presentation/meetings_screen.dart';
import 'package:jalase_negar/features/models/application/models_controller.dart';
import 'package:jalase_negar/features/plans/data/billing_models.dart';
import 'package:jalase_negar/features/people/application/people_providers.dart';
import 'package:jalase_negar/features/settings/application/connection_controller.dart'
    as conn;
import 'package:jalase_negar/features/upload/upload_controller.dart';

/// The signed-in personal account shows how much processing time is left on
/// the sessions list, not only after it runs out.
void main() {
  for (final perpetual in [false, true]) {
    testWidgets('a personal account sees its remaining hours above the list', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(400, 800);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      final router = GoRouter(
        routes: [
          ShellRoute(
            builder: (context, state, child) => ShellScreen(child: child),
            routes: [
              GoRoute(
                path: '/',
                builder: (context, state) => const MeetingsScreen(),
              ),
            ],
          ),
          GoRoute(
            path: '/plans',
            builder: (context, state) => const Scaffold(body: Text('پلن‌ها')),
          ),
        ],
      );
      addTearDown(router.dispose);
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            meetingsProvider.overrideWith((ref) async => []),
            uploadQueueProvider.overrideWith(_Idle.new),
            speakerAnalysisProvider.overrideWith(_IdleAnalysis.new),
            speakerSyncProvider.overrideWith(_IdleSpeakerSync.new),
            modelsControllerProvider.overrideWith(_ReadyModels.new),
            conn.connectionControllerProvider.overrideWith(
              _PersonalConnection.new,
            ),
            conn.usageProvider.overrideWithValue(
              const AsyncValue.data(
                UsageInfo(unlimited: false, planHours: 10, remainingHours: 2.5),
              ),
            ),
            subscriptionProvider.overrideWithValue(
              AsyncValue.data(
                SubscriptionInfo(
                  status: 'active',
                  daysLeft: perpetual ? 0 : 3,
                  perpetual: perpetual,
                  periodEnd: perpetual
                      ? null
                      : DateTime.now().add(const Duration(days: 2, hours: 12)),
                  planName: 'نقره‌ای',
                ),
              ),
            ),
          ],
          child: MaterialApp.router(
            theme: buildAppTheme(),
            builder: (context, child) =>
                Directionality(textDirection: TextDirection.rtl, child: child!),
            routerConfig: router,
          ),
        ),
      );
      await tester.pump();
      await tester.pump(const Duration(milliseconds: 500));

      expect(find.text('۲٫۵ ساعت اعتبار'), findsOneWidget);
      expect(
        find.textContaining('۳ روز دیگر'),
        perpetual ? findsNothing : findsOneWidget,
      );
      expect(
        find.textContaining('دورهٔ پلن'),
        perpetual ? findsNothing : findsOneWidget,
      );

      // The "forward" chevron is chevron_right, which mirrors to point left in
      // RTL; chevron_left would mirror the other way and point back at the text.
      expect(
        find.byIcon(Icons.chevron_right),
        findsNWidgets(perpetual ? 1 : 2),
      );
      expect(find.byIcon(Icons.chevron_left), findsNothing);

      // Both strips share one padding/gap rhythm so they line up above the list.
      for (final strip in tester.widgetList<Ink>(
        find.descendant(of: find.byType(InkWell), matching: find.byType(Ink)),
      )) {
        expect(
          strip.padding,
          const EdgeInsetsDirectional.only(
            start: 12,
            end: 8,
            top: 9,
            bottom: 9,
          ),
        );
      }

      await tester.tap(find.text('مدیریت'));
      await tester.pumpAndSettle();
      expect(find.text('پلن‌ها'), findsOneWidget);
    });
  }
}

class _PersonalConnection extends conn.ConnectionController {
  @override
  Future<conn.ConnectionState> build() async => const conn.ConnectionState(
    connection: PlatformConnection(
      serverUrl: 'https://example.test',
      userName: 'کاربر',
      tenantName: 'حساب شخصی',
      tokenPrefix: 'jn_',
      personal: true,
      accountId: 'tenant-1',
    ),
  );
}

class _Idle extends UploadController {
  @override
  UploadState build() => const UploadState();
}

class _IdleAnalysis extends SpeakerAnalysisController {
  @override
  SpeakerAnalysisState build() => const SpeakerAnalysisState();
}

class _IdleSpeakerSync extends SpeakerSyncController {
  @override
  SpeakerSyncState build() => const SpeakerSyncState();
}

class _ReadyModels extends ModelsController {
  @override
  ModelsState build() => ModelsState(
    loading: false,
    items: [
      for (final spec in ModelCatalog.all)
        ModelItemState(spec: spec, installed: true, selected: true),
    ],
  );
}
