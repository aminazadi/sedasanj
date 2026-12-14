import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/providers.dart';

const kSpeakerAnalysisTimingSettingKey = 'speaker_analysis_timing';

/// When the speakers of a meeting are identified.
enum SpeakerAnalysisTiming {
  /// While recording: every finished utterance is named on the spot, so the
  /// meeting is ready to send as soon as the recording ends.
  live('live'),

  /// After recording: the whole file is analysed in one precise pass.
  afterRecording('after_recording');

  const SpeakerAnalysisTiming(this.storageValue);

  final String storageValue;

  static SpeakerAnalysisTiming fromStorage(String? value) => values.firstWhere(
    (timing) => timing.storageValue == value,
    orElse: () => SpeakerAnalysisTiming.live,
  );
}

/// Whether speaker analysis runs during the recording or afterwards.
///
/// A re-analysis from the meeting details stays available in both modes.
final speakerAnalysisTimingProvider =
    AsyncNotifierProvider<SpeakerAnalysisTimingNotifier, SpeakerAnalysisTiming>(
      SpeakerAnalysisTimingNotifier.new,
    );

class SpeakerAnalysisTimingNotifier
    extends AsyncNotifier<SpeakerAnalysisTiming> {
  @override
  Future<SpeakerAnalysisTiming> build() async {
    final database = ref.watch(appDatabaseProvider.future);
    try {
      return SpeakerAnalysisTiming.fromStorage(
        await (await database).getSetting(kSpeakerAnalysisTimingSettingKey),
      );
    } catch (_) {
      return SpeakerAnalysisTiming.live;
    }
  }

  Future<void> set(SpeakerAnalysisTiming timing) async {
    final db = await ref.read(appDatabaseProvider.future);
    await db.setSetting(kSpeakerAnalysisTimingSettingKey, timing.storageValue);
    state = AsyncData(timing);
  }
}
