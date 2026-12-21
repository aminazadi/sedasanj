import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/asr/vad_segment_engine.dart';
import 'package:jalase_negar/core/io/app_paths.dart';
import 'package:jalase_negar/core/models/model_catalog.dart';
import 'package:jalase_negar/core/models/model_spec.dart';
import 'package:jalase_negar/core/models/model_store.dart';
import 'package:jalase_negar/core/platform/cpu_budget.dart';
import 'package:jalase_negar/core/providers.dart';
import 'package:jalase_negar/features/models/application/models_controller.dart';
import 'package:jalase_negar/features/people/application/people_providers.dart';
import 'package:jalase_negar/features/recording/application/live_engine_provider.dart';
import 'package:jalase_negar/features/settings/application/speaker_analysis_timing_controller.dart';
import 'package:jalase_negar/features/settings/application/speaker_diarization_controller.dart';

import 'people/people_test_support.dart';

class _Installed extends ModelStore {
  _Installed(super.paths);
  @override
  Future<bool> isInstalled(ModelSpec spec) async => true;
}

void main() {
  test(
    'live setup honors opt-in, timing, power and anonymous enrollment',
    () async {
      final (db, dir) = await openTestDb();
      addTearDown(() async {
        await db.db.close();
        dir.deleteSync(recursive: true);
      });
      await db.setSetting(
        kAsrModelSettingKey,
        ModelCatalog.shenavaKoochikRnnt.id,
      );
      await db.setSetting(kCpuCoresSettingKey, '1');
      final container = ProviderContainer(
        overrides: [
          appDatabaseProvider.overrideWith((ref) async => db),
          modelStoreProvider.overrideWith(
            (ref) async => _Installed(AppPaths.at(dir)),
          ),
          peopleRepositoryProvider.overrideWith((ref) async => repoFor(db)),
        ],
      );
      addTearDown(container.dispose);
      Future<VadSegmentConfig> config() async {
        final setup = await container.read(liveEngineBuilderProvider)();
        return (setup.engine as VadSegmentEngine).config;
      }

      expect((await config()).speakers, isNull);
      await container
          .read(speakerDiarizationEnabledProvider.notifier)
          .setEnabled(true);
      final live = await config();
      expect(live.speakers!.embeddingPath, isNotEmpty);
      expect(live.speakers!.enrolled, isEmpty);
      expect(live.speakers!.threads, 1);
      expect(live.numThreads, 1);
      await db.setSetting(kSpeakerIdSettingKey, '0');
      expect((await config()).speakers, isNull);
      await db.setSetting(kSpeakerIdSettingKey, '1');
      await container
          .read(speakerAnalysisTimingProvider.notifier)
          .set(SpeakerAnalysisTiming.afterRecording);
      expect((await config()).speakers, isNull);
    },
  );
}
