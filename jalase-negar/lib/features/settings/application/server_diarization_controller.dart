import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/providers.dart';

const kServerDiarizationSettingKey = 'server_diarization_enabled';

/// Whether whole-meeting speaker diarization may run on SedaSanj's server.
///
/// The server path is faster than the phone and keeps labels consistent for
/// long recordings, but it sends meeting audio to the server. It requires
/// separate opt-in; otherwise permitted speaker analysis stays on the device.
final serverDiarizationEnabledProvider =
    AsyncNotifierProvider<ServerDiarizationNotifier, bool>(
      ServerDiarizationNotifier.new,
    );

class ServerDiarizationNotifier extends AsyncNotifier<bool> {
  @override
  Future<bool> build() async {
    final database = ref.watch(appDatabaseProvider.future);
    try {
      return await (await database).getSetting(kServerDiarizationSettingKey) ==
          '1';
    } catch (_) {
      return false;
    }
  }

  Future<void> setEnabled(bool enabled) async {
    final db = await ref.read(appDatabaseProvider.future);
    await db.setSetting(kServerDiarizationSettingKey, enabled ? '1' : '0');
    state = AsyncData(enabled);
  }
}
