import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/db/app_database.dart';
import 'package:jalase_negar/core/providers.dart';
import 'package:jalase_negar/features/settings/application/speaker_analysis_timing_controller.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  setUpAll(sqfliteFfiInit);

  test(
    'speaker analysis runs during recording unless chosen otherwise',
    () async {
      final db = await AppDatabase.open(
        inMemoryDatabasePath,
        factory: databaseFactoryFfi,
      );
      addTearDown(db.db.close);
      final container = ProviderContainer(
        overrides: [appDatabaseProvider.overrideWith((ref) => db)],
      );
      addTearDown(container.dispose);

      expect(
        await container.read(speakerAnalysisTimingProvider.future),
        SpeakerAnalysisTiming.live,
      );
      await db.setSetting(kSpeakerAnalysisTimingSettingKey, 'unknown');
      container.invalidate(speakerAnalysisTimingProvider);
      expect(
        await container.read(speakerAnalysisTimingProvider.future),
        SpeakerAnalysisTiming.live,
      );

      await container
          .read(speakerAnalysisTimingProvider.notifier)
          .set(SpeakerAnalysisTiming.afterRecording);
      expect(
        await db.getSetting(kSpeakerAnalysisTimingSettingKey),
        'after_recording',
      );
      expect(
        container.read(speakerAnalysisTimingProvider).value,
        SpeakerAnalysisTiming.afterRecording,
      );
    },
  );
}
