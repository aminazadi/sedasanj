import 'package:flutter/material.dart' hide ConnectionState;
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/router.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/core/db/app_database.dart';
import 'package:jalase_negar/core/platform/api_client.dart';
import 'package:jalase_negar/core/platform/platform_config.dart';
import 'package:jalase_negar/core/providers.dart';
import 'package:jalase_negar/features/catalog/application/catalog_providers.dart';
import 'package:jalase_negar/features/documents/application/library_providers.dart';
import 'package:jalase_negar/features/documents/presentation/documents_tab.dart';
import 'package:jalase_negar/features/meetings/application/meeting_providers.dart';
import 'package:jalase_negar/features/models/application/models_controller.dart';
import 'package:jalase_negar/features/people/application/people_providers.dart';
import 'package:jalase_negar/features/recording/application/recorder_controller.dart';
import 'package:jalase_negar/features/settings/application/connection_controller.dart';
import 'package:jalase_negar/features/upload/upload_controller.dart';
import 'package:sqflite/sqflite.dart';

void main() {
  // The shell route keeps its own nested navigator (go_router builds one per
  // ShellRoute), so a plain Navigator.push from a shell tab opens the page
  // inside the shell body: the shell header and bottom bar stay on screen and
  // the page shows two headers. Opening a document from the library must take
  // over the whole window instead.
  testWidgets('opening a document from the library hides the shell chrome', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          appDatabaseProvider.overrideWith((ref) async => _SeenDatabase()),
          meetingsProvider.overrideWith((ref) async => []),
          modelsControllerProvider.overrideWith(_IdleModels.new),
          recorderControllerProvider.overrideWith(_IdleRecorder.new),
          uploadQueueProvider.overrideWith(_IdleUpload.new),
          speakerSyncProvider.overrideWith(_IdleSpeakerSync.new),
          speakerAnalysisProvider.overrideWith(_IdleAnalysis.new),
          connectionControllerProvider.overrideWith(_SignedIn.new),
          outputTypesProvider.overrideWith((ref) => Stream.value(const [])),
          documentsLibraryProvider.overrideWith(
            (ref, query) async => const DocumentsLibraryPage(
              total: 1,
              items: [
                LibraryDocument(
                  id: 'd1',
                  meetingId: 'm1',
                  meetingTitle: 'جلسهٔ هیئت‌مدیره',
                  outputType: 'minutes',
                  status: 'done',
                  progressPct: 100,
                ),
              ],
            ),
          ),
          documentDetailProvider.overrideWith(
            (ref, id) async => const DocumentDetail(
              info: DocumentInfo(
                id: 'd1',
                outputType: 'minutes',
                status: 'done',
                progressPct: 100,
              ),
              markdown: '# تقریر جلسه\n\n## خلاصه\n\nمتن نمونه.',
            ),
          ),
        ],
        child: Consumer(
          builder: (context, ref, child) => MaterialApp.router(
            routerConfig: ref.watch(routerProvider),
            theme: buildAppTheme(),
            locale: const Locale('fa'),
            supportedLocales: const [Locale('fa')],
            localizationsDelegates: GlobalMaterialLocalizations.delegates,
          ),
        ),
      ),
    );
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 800));

    // The library lives in a shell tab, so the shell chrome is on screen.
    await tester.tap(find.text('اسناد'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));
    expect(find.text('جلسهٔ هیئت‌مدیره'), findsOneWidget);
    expect(find.byType(DrawerButton).hitTestable(), findsOneWidget);
    expect(find.text('جلسات').hitTestable(), findsOneWidget);

    await tester.tap(find.text('جلسهٔ هیئت‌مدیره'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 500));

    // The reader covers the shell: only its own header and actions remain.
    expect(find.byType(DocumentScreen), findsOneWidget);
    expect(find.byType(DrawerButton).hitTestable(), findsNothing);
    expect(find.text('جلسات').hitTestable(), findsNothing);
    expect(find.byTooltip('کپی').hitTestable(), findsOneWidget);
    expect(tester.getTopLeft(find.byType(DocumentScreen)).dy, 0);

    await tester.pumpWidget(const SizedBox());
  });
}

/// Both the intro slides and the guided tour count as seen.
class _SeenDatabase implements AppDatabase {
  @override
  Database get db => throw UnsupportedError('SQL is not needed in this test');

  @override
  Future<String?> getSetting(String key) async => '1';

  @override
  Future<void> setSetting(String key, String value) async {}

  @override
  Future<void> setSettings(Map<String, String> values) async {}

  @override
  Future<void> deleteSetting(String key) async {}

  @override
  Future<void> wipeUserData() async {}
}

class _SignedIn extends ConnectionController {
  @override
  Future<ConnectionState> build() async => ConnectionState(
    connection: PlatformConnection(
      serverUrl: 'https://sedasanj.test',
      userName: 'کاربر',
      tenantName: '',
      tokenPrefix: 'jn_test',
      personal: true,
    ),
  );
}

class _IdleModels extends ModelsController {
  @override
  ModelsState build() => const ModelsState(loading: false);
}

class _IdleRecorder extends RecorderController {
  @override
  RecorderState build() => const RecorderState();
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
