import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/db/app_database.dart';
import 'package:jalase_negar/core/providers.dart';
import 'package:jalase_negar/features/settings/application/speaker_diarization_controller.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  setUpAll(sqfliteFfiInit);

  test('speaker detection requires explicit opt-in', () async {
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
      await container.read(speakerDiarizationEnabledProvider.future),
      isFalse,
    );
    await db.setSetting(kSpeakerDiarizationSettingKey, 'unknown');
    container.invalidate(speakerDiarizationEnabledProvider);
    expect(
      await container.read(speakerDiarizationEnabledProvider.future),
      isFalse,
    );

    await container
        .read(speakerDiarizationEnabledProvider.notifier)
        .setEnabled(false);
    expect(await db.getSetting(kSpeakerDiarizationSettingKey), '0');
    expect(container.read(speakerDiarizationEnabledProvider).value, isFalse);

    await container
        .read(speakerDiarizationEnabledProvider.notifier)
        .setEnabled(true);
    expect(await db.getSetting(kSpeakerDiarizationSettingKey), '1');
    expect(container.read(speakerDiarizationEnabledProvider).value, isTrue);
  });
}
