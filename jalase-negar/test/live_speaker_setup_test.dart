import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/io/app_paths.dart';
import 'package:jalase_negar/core/models/model_catalog.dart';
import 'package:jalase_negar/core/models/model_spec.dart';
import 'package:jalase_negar/core/models/model_store.dart';
import 'package:jalase_negar/core/providers.dart';
import 'package:jalase_negar/features/models/application/models_controller.dart';
import 'package:jalase_negar/features/people/application/people_providers.dart';
import 'package:jalase_negar/features/recording/application/live_engine_provider.dart';

import 'people/people_test_support.dart';

class _Installed extends ModelStore {
  _Installed(super.paths);
  @override
  Future<bool> isInstalled(ModelSpec spec) async => true;
}

void main() {
  test(
    'live setup is unavailable without a bundled TinyASR engine',
    () async {
      final (db, dir) = await openTestDb();
      addTearDown(() async {
        await db.db.close();
        dir.deleteSync(recursive: true);
      });
      await db.setSetting(
        kAsrModelSettingKey,
        ModelCatalog.tinyAsrEnFa.id,
      );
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
      final setup = await container.read(liveEngineBuilderProvider)();
      // Without the native library bundled, TinyASR cannot run.
      expect(setup.engine, isNull);
      expect(setup.unavailableReason, isNotNull);
    },
  );
}