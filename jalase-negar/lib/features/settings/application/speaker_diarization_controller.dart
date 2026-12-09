import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/providers.dart';

const kSpeakerDiarizationSettingKey = 'speaker_diarization_enabled';

/// Whether the app may detect speakers at all: live naming while recording,
/// and the whole-recording analysis after it (on the server or the device).
///
/// Absent means on. Turning it off stops every speaker pass and releases the
/// meetings waiting for one, so nothing is held back from being sent.
final speakerDiarizationEnabledProvider =
    AsyncNotifierProvider<SpeakerDiarizationEnabled, bool>(
      SpeakerDiarizationEnabled.new,
    );

class SpeakerDiarizationEnabled extends AsyncNotifier<bool> {
  @override
  Future<bool> build() async {
    final db = await ref.watch(appDatabaseProvider.future);
    return await db.getSetting(kSpeakerDiarizationSettingKey) != '0';
  }

  Future<void> setEnabled(bool enabled) async {
    final db = await ref.read(appDatabaseProvider.future);
    await db.setSetting(kSpeakerDiarizationSettingKey, enabled ? '1' : '0');
    state = AsyncData(enabled);
  }
}
