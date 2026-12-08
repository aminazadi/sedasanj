import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/db/app_database.dart';
import 'package:jalase_negar/core/providers.dart';
import 'package:jalase_negar/features/recording/application/live_engine_provider.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  setUpAll(sqfliteFfiInit);
  test('asks by default and persists the remembered choice', () async {
    final db = await AppDatabase.open(
      inMemoryDatabasePath,
      factory: databaseFactoryFfi,
    );
    final container = ProviderContainer(
      overrides: [appDatabaseProvider.overrideWith((ref) => db)],
    );
    addTearDown(container.dispose);
    expect(await container.read(askSendAfterRecordingProvider.future), isTrue);
    await container.read(sendTranscriptEnabledProvider.notifier).set(false);
    await container.read(askSendAfterRecordingProvider.notifier).set(false);
    expect(await db.getSetting(kAskSendAfterRecordingKey), '0');
    expect(await db.getSetting(kSendTranscriptSettingKey), '0');
    container.invalidate(askSendAfterRecordingProvider);
    container.invalidate(sendTranscriptEnabledProvider);
    expect(await container.read(askSendAfterRecordingProvider.future), isFalse);
    expect(await container.read(sendTranscriptEnabledProvider.future), isFalse);
  });
}
