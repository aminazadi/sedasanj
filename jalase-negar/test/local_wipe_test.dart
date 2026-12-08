import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/db/app_database.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

void main() {
  setUpAll(() {
    sqfliteFfiInit();
  });

  test(
    'deleting the account leaves no local meetings, people or chunks',
    () async {
      final database = await AppDatabase.open(
        inMemoryDatabasePath,
        factory: databaseFactoryFfi,
      );
      final db = database.db;

      await db.insert('meetings', {
        'id': 'm1',
        'title': 'جلسهٔ آزمایشی',
        'created_at': 1,
        'duration_ms': 1000,
        'audio_path': '/tmp/m1.wav',
        'sample_rate': 16000,
        'channels': 1,
        'status': 'done',
      });
      await db.insert('segments', {
        'meeting_id': 'm1',
        'channel': 0,
        't_start_ms': 0,
        't_end_ms': 500,
        'text': 'سلام',
      });
      await db.insert('people', {
        'client_id': 'p1',
        'display_name': 'شخص آزمایشی',
        'updated_at': 1,
      });
      await db.insert('settings', {'key': 'theme', 'value': 'dark'});
      await db.insert('meeting_send_cancellations', {
        'meeting_id': 'm1',
        'account_id': 'account1',
        'origin': 'personal',
      });

      await database.wipeUserData();

      for (final table in const [
        'meetings',
        'segments',
        'people',
        'meeting_send_cancellations',
      ]) {
        final rows = await db.query(table);
        expect(rows, isEmpty, reason: '$table should be empty');
      }
      // Device preferences are not the person's data and stay.
      final settings = await db.query('settings');
      expect(settings, hasLength(1));

      await db.close();
    },
  );
}
