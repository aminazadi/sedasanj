import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/providers.dart';

const kSpeakerDiarizationSettingKey = 'speaker_diarization_enabled';

/// Whether the app may detect speakers at all: live naming while recording,
/// and the whole-recording analysis after it (on the server or the device).
///
/// Only an explicit opt-in allows analysis. Pending meetings are released
/// for upload when analysis is off.
final speakerDiarizationEnabledProvider =
    AsyncNotifierProvider<SpeakerDiarizationEnabled, bool>(
      SpeakerDiarizationEnabled.new,
    );

class SpeakerDiarizationEnabled extends AsyncNotifier<bool> {
  @override
  Future<bool> build() async {
    final database = ref.watch(appDatabaseProvider.future);
    try {
      return await (await database).getSetting(kSpeakerDiarizationSettingKey) ==
          '1';
    } catch (_) {
      return false;
    }
  }

  Future<void> setEnabled(bool enabled) async {
    final db = await ref.read(appDatabaseProvider.future);
    await db.setSetting(kSpeakerDiarizationSettingKey, enabled ? '1' : '0');
    state = AsyncData(enabled);
  }
}
