import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/db/app_database.dart';
import 'package:jalase_negar/core/providers.dart';
import 'package:jalase_negar/features/settings/application/server_diarization_controller.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  setUpAll(sqfliteFfiInit);

  test('server diarization requires explicit opt-in', () async {
    final db = await AppDatabase.open(
      inMemoryDatabasePath,
      factory: databaseFactoryFfi,
    );
    final container = ProviderContainer(
      overrides: [appDatabaseProvider.overrideWith((ref) => db)],
    );
    addTearDown(container.dispose);

    expect(
      await container.read(serverDiarizationEnabledProvider.future),
      isFalse,
    );
    await db.setSetting(kServerDiarizationSettingKey, 'unknown');
    container.invalidate(serverDiarizationEnabledProvider);
    expect(
      await container.read(serverDiarizationEnabledProvider.future),
      isFalse,
    );

    await container
        .read(serverDiarizationEnabledProvider.notifier)
        .setEnabled(false);
    expect(await db.getSetting(kServerDiarizationSettingKey), '0');
    expect(container.read(serverDiarizationEnabledProvider).value, isFalse);

    await container
        .read(serverDiarizationEnabledProvider.notifier)
        .setEnabled(true);
    expect(await db.getSetting(kServerDiarizationSettingKey), '1');
    expect(container.read(serverDiarizationEnabledProvider).value, isTrue);
  });
}
