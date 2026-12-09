import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/legacy.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:jalase_negar/app/shell_screen.dart';
import 'package:jalase_negar/app/widgets/ss_widgets.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/core/models/model_catalog.dart';
import 'package:jalase_negar/core/platform/api_client.dart';
import 'package:jalase_negar/core/platform/platform_config.dart';
import 'package:jalase_negar/features/meetings/application/meeting_providers.dart';
import 'package:jalase_negar/features/meetings/application/meeting_sync.dart';
import 'package:jalase_negar/features/meetings/data/meeting.dart';
import 'package:jalase_negar/features/meetings/presentation/meetings_screen.dart';
import 'package:jalase_negar/features/models/application/models_controller.dart';
import 'package:jalase_negar/features/people/application/people_providers.dart';
import 'package:jalase_negar/features/upload/upload_controller.dart';

// The search box and status filter live in the app shell's header (not on
// the meetings screen itself), so these tests drive ShellScreen as a whole.

const _connection = PlatformConnection(
  serverUrl: 'https://example.test',
  userName: '',
  tenantName: '',
  tokenPrefix: '',
  accountId: 'owner',
  personal: true,
);
const _scope = (
  connection: _connection,
  workspace: kWorkspacePrimary,
  linkId: null as String?,
  linkDestination: null as String?,
);
const _orgScope = (
  connection: _connection,
  workspace: kWorkspaceOrg,
  linkId: 'link-1' as String?,
  linkDestination: 'org' as String?,
);
final _signedIn = StateProvider<bool>((ref) => false);

Meeting _meeting(
  String id,
  String title,
  MeetingStatus status, {
  String? error,
}) => Meeting(
  id: id,
  title: title,
  createdAt: DateTime(2026, 11, 4),
  duration: const Duration(seconds: 30),
  audioPath: '/$id.wav',
  sampleRate: 16000,
  channels: 1,
  status: status,
  error: error,
);

void main() {
  final a = _meeting('a', 'جلسهٔ الف', MeetingStatus.complete);
  final b = _meeting(
    'b',
    'جلسهٔ ب',
    MeetingStatus.failed,
    error:
        'پردازش جلسه در صداسنج ناموفق بود؛ در پنل صداسنج «تلاش مجدد» را بزنید.',
  );

  Future<void> pump(
    WidgetTester tester, {
    List<MeetingSyncScope> scopes = const [_scope],
    Future<List<SyncedMeeting>> Function(MeetingSyncScope)? sync,
    Brightness brightness = Brightness.light,
  }) async {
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
      ],
    );
    addTearDown(router.dispose);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          if (sync != null) ...[
            meetingSyncScopesProvider.overrideWith(
              (ref) => ref.watch(_signedIn) ? scopes : [],
            ),
            for (final scope in scopes)
              meetingSyncProvider(scope).overrideWith((ref) => sync(scope)),
          ],
          meetingsProvider.overrideWith((ref) async => [a, b]),
          meetingPreviewProvider('a').overrideWith((ref) async => ''),
          meetingPreviewProvider('b').overrideWith((ref) async => ''),
          transcriptMatchesProvider('بودجه').overrideWith((ref) async => {'b'}),
          uploadQueueProvider.overrideWith(_Idle.new),
          speakerAnalysisProvider.overrideWith(_IdleAnalysis.new),
          speakerSyncProvider.overrideWith(_IdleSpeakerSync.new),
          modelsControllerProvider.overrideWith(_ReadyModels.new),
        ],
        child: MaterialApp.router(
          theme: buildAppTheme(brightness),
          builder: (context, child) =>
              Directionality(textDirection: TextDirection.rtl, child: child!),
          routerConfig: router,
        ),
      ),
    );
    // Not pumpAndSettle: ShellScreen's record button pulses forever.
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));
  }

  testWidgets('shows sync progress and adds meetings without restarting', (
    tester,
  ) async {
    var request = Completer<List<SyncedMeeting>>();
    await pump(
      tester,
      sync: (_) => request.future,
      brightness: Brightness.dark,
    );
    final container = ProviderScope.containerOf(
      tester.element(find.byType(MeetingsScreen)),
    );
    expect(find.byType(LinearProgressIndicator), findsNothing);

    container.read(_signedIn.notifier).state = true;
    await tester.pump();
    expect(find.text('در حال همگام‌سازی جلسات حساب شخصی…'), findsOneWidget);
    expect(find.text('جلسهٔ الف'), findsOneWidget);

    request.completeError(StateError('Incomplete remote page'));
    await tester.pump();
    expect(find.textContaining(meetingSyncErrorCode), findsOneWidget);
    expect(find.text('جلسهٔ الف'), findsOneWidget);

    request = Completer<List<SyncedMeeting>>();
    await tester.tap(find.text('تلاش مجدد'));
    await tester.pump();
    expect(find.byType(SsSyncProgressBar), findsOneWidget);
    request.complete([
      SyncedMeeting(
        CloudMeeting.fromJson({
          'id': 'remote',
          'client_meeting_id': 'other-device',
          'title': 'جلسهٔ ابری',
          'started_at': '2026-12-08T10:00:00Z',
          'status': 'complete',
        }),
        _scope,
        'personal',
      ),
    ]);
    await tester.pump();
    expect(find.text('جلسهٔ ابری'), findsOneWidget);
    expect(find.byType(LinearProgressIndicator), findsNothing);
    final dateHeader = tester.widget<Text>(find.text('آبان ۱۴۰۵'));
    expect(dateHeader.style?.color, SsColors.dark.primaryDark);

    final reload = tester.binding.reassembleApplication();
    await tester.pump();
    await reload;
    expect(tester.takeException(), isNull);
    expect(find.text('آبان ۱۴۰۵'), findsOneWidget);

    container.read(_signedIn.notifier).state = false;
    await tester.pump();
    expect(find.text('جلسهٔ ابری'), findsNothing);
    expect(find.text('جلسهٔ الف'), findsOneWidget);
  });

  testWidgets(
    'shows one sync progress bar for personal account and organization',
    (tester) async {
      final personal = Completer<List<SyncedMeeting>>();
      final org = Completer<List<SyncedMeeting>>();
      await pump(
        tester,
        scopes: const [_scope, _orgScope],
        sync: (scope) =>
            scope.workspace == kWorkspaceOrg ? org.future : personal.future,
      );
      final container = ProviderScope.containerOf(
        tester.element(find.byType(MeetingsScreen)),
      );

      container.read(_signedIn.notifier).state = true;
      await tester.pump();
      expect(
        find.text('در حال همگام‌سازی جلسات حساب شخصی و سازمان…'),
        findsOneWidget,
      );
      expect(find.byType(SsSyncProgressBar), findsOneWidget);

      personal.complete([]);
      await tester.pump();
      expect(find.byType(SsSyncProgressBar), findsOneWidget);

      org.complete([]);
      await tester.pump();
      expect(find.byType(SsSyncProgressBar), findsNothing);
    },
  );

  testWidgets('meeting cards group metadata and show actionable failure text', (
    tester,
  ) async {
    await pump(tester);

    final completeTile = find.byKey(const ValueKey('dismiss-a'));
    final failedTile = find.byKey(const ValueKey('dismiss-b'));
    final calendar = find.descendant(
      of: completeTile,
      matching: find.byIcon(Icons.calendar_today_outlined),
    );
    final timer = find.descendant(
      of: completeTile,
      matching: find.byIcon(Icons.timer_outlined),
    );
    expect(tester.getCenter(timer).dy, tester.getCenter(calendar).dy);
    expect(tester.getCenter(timer).dx, lessThan(tester.getCenter(calendar).dx));

    final failureMessage = find.text(
      'پردازش ناموفق بود؛ در پنل صداسنج «تلاش مجدد» را بزنید.',
    );
    expect(failureMessage, findsOneWidget);
    expect(
      find.descendant(of: failedTile, matching: failureMessage),
      findsOneWidget,
    );
    expect(find.text('پردازش ناموفق بود'), findsNothing);
    expect(tester.takeException(), isNull);
  });

  testWidgets('search finds a meeting by its transcript text', (tester) async {
    await pump(tester);
    expect(find.text('جلسهٔ الف'), findsOneWidget);
    await tester.tap(find.byTooltip('جست‌وجو'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));
    await tester.enterText(find.byType(TextField), 'بودجه');
    await tester.pump(const Duration(milliseconds: 400));
    await tester.pump(const Duration(milliseconds: 500));
    expect(find.text('جلسهٔ الف'), findsNothing);
    expect(find.text('جلسهٔ ب'), findsOneWidget);

    // Closing search drops the query and returns to the normal header.
    await tester.tap(find.byTooltip('بستن جست‌وجو'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));
    expect(find.byType(TextField), findsNothing);
    expect(find.text('جلسهٔ الف'), findsOneWidget);
  });

  testWidgets('filters live in a popup menu in the header', (tester) async {
    await pump(tester);
    expect(find.text('ناموفق'), findsNothing);
    await tester.tap(find.byTooltip('فیلتر جلسه‌ها'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));
    await tester.tap(find.text('ناموفق'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));
    expect(find.text('جلسهٔ الف'), findsNothing);
    expect(find.text('جلسهٔ ب'), findsOneWidget);
  });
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
