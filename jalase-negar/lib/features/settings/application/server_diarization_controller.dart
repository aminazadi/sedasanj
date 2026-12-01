import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/providers.dart';

const kServerDiarizationSettingKey = 'server_diarization_enabled';

/// Whether whole-meeting speaker diarization may run on SedaSanj's server.
///
/// The server path is faster than the phone and keeps labels consistent for
/// long recordings, but it sends the meeting audio to the server. The owner can
/// turn it off; the app then always diarizes on the device.
final serverDiarizationEnabledProvider =
    AsyncNotifierProvider<ServerDiarizationNotifier, bool>(
      ServerDiarizationNotifier.new,
    );

class ServerDiarizationNotifier extends AsyncNotifier<bool> {
  @override
  Future<bool> build() async {
    final db = await ref.watch(appDatabaseProvider.future);
    final raw = await db.getSetting(kServerDiarizationSettingKey);
    return raw != '0';
  }

  Future<void> setEnabled(bool enabled) async {
    final db = await ref.read(appDatabaseProvider.future);
    await db.setSetting(kServerDiarizationSettingKey, enabled ? '1' : '0');
    state = AsyncData(enabled);
  }
}
