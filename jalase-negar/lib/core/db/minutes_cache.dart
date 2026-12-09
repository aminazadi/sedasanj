import 'package:sqflite/sqflite.dart';

import 'app_database.dart';

/// Server-built minutes kept on the device so they stay readable after the
/// network or the account is gone. Mirrors [DocumentCache].
class MinutesCache {
  MinutesCache(this._db);

  final AppDatabase _db;

  Future<void> cacheMinutes({
    required String remoteMeetingId,
    required String status,
    required bool processing,
    required int progressPct,
    String? progressDetail,
    String? markdown,
    String? errorCode,
  }) async {
    await _db.db.insert('minutes_cache', {
      'remote_meeting_id': remoteMeetingId,
      'status': status,
      'processing': processing ? 1 : 0,
      'progress_pct': progressPct,
      'progress_detail': progressDetail,
      'markdown': markdown,
      'error_code': errorCode,
      'updated_at': DateTime.now().millisecondsSinceEpoch,
    }, conflictAlgorithm: ConflictAlgorithm.replace);
  }

  Future<Map<String, Object?>?> cachedMinutes(String remoteMeetingId) async {
    final rows = await _db.db.query(
      'minutes_cache',
      where: 'remote_meeting_id = ?',
      whereArgs: [remoteMeetingId],
    );
    return rows.isEmpty ? null : rows.first;
  }
}
