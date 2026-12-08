import 'dart:io';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/db/app_database.dart';
import 'package:jalase_negar/core/platform/distribution.dart';
import 'package:jalase_negar/core/platform/platform_config.dart';
import 'package:jalase_negar/core/providers.dart';
import 'package:jalase_negar/features/settings/application/server_endpoint.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  test(
    'server setting persists, normalizes, and rejects unsafe addresses',
    () async {
      sqfliteFfiInit();
      final dir = Directory.systemTemp.createTempSync('server-endpoint');
      final db = await AppDatabase.open(
        '${dir.path}/app.db',
        factory: databaseFactoryFfi,
      );
      addTearDown(() async {
        await db.db.close();
        dir.deleteSync(recursive: true);
      });
      ProviderContainer container() => ProviderContainer(
        overrides: [appDatabaseProvider.overrideWith((ref) async => db)],
      );
      final first = container();
      expect(
        await first.read(serverEndpointProvider.future),
        kDefaultServerUrl,
      );
      await first
          .read(serverEndpointProvider.notifier)
          .save('https://example.test/');
      expect(
        first.read(serverEndpointProvider).requireValue,
        'https://example.test',
      );
      await expectLater(
        first
            .read(serverEndpointProvider.notifier)
            .save('https://user:pass@example.test'),
        throwsA(isA<ConfigParseException>()),
      );
      first.dispose();
      final second = container();
      addTearDown(second.dispose);
      expect(
        await second.read(serverEndpointProvider.future),
        'https://example.test',
      );
    },
  );
}
