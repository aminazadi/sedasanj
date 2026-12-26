import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/asr/tinyasr_live_engine_stub.dart'
    if (dart.library.ffi) '../../../core/asr/tinyasr_live_engine.dart';
import '../../../core/asr/transcriber.dart' show autoCorrectPersianText;
import '../../../core/models/model_catalog.dart';
import '../../../core/platform/cpu_budget.dart';
import '../../../core/providers.dart';
import '../../../core/text/persian_lexicon.dart';
import '../../models/application/models_controller.dart';
import '../data/meeting.dart';
import 'meeting_providers.dart';

const recoveryFailure =
    'رونویسی فایل انجام نشد (JN-ASR-0005). مدل‌های رونویسی را فعال کنید و برای WAV تک‌کاناله دوباره تلاش کنید.';

bool get canRecoverTranscript => hasBundledTinyAsr;

final recoveringMeetingProvider = NotifierProvider<RecoveringMeeting, String?>(
  RecoveringMeeting.new,
);

class RecoveringMeeting extends Notifier<String?> {
  @override
  String? build() => null;

  Future<String> recover(Meeting meeting) async {
    if (state != null) return 'رونویسی دیگری در حال انجام است؛ صبر کنید.';
    state = meeting.id;
    try {
      final db = await ref.read(appDatabaseProvider.future);
      final store = await ref.read(modelStoreProvider.future);
      final spec = ModelCatalog.tinyAsrById(
        await db.getSetting(kAsrModelSettingKey),
      );
      if (spec == null ||
          !hasBundledTinyAsr ||
          !await store.isInstalled(spec)) {
        return recoveryFailure;
      }
      final storedLanguage = await db.getSetting(kAsrLanguageSettingKey);
      final language = spec.languages.contains(storedLanguage)
          ? storedLanguage!
          : (spec.defaultLanguage ?? '');
      final repo = await ref.read(meetingRepositoryProvider.future);
      final current = await repo.byId(meeting.id);
      if (current != meeting ||
          current?.status != MeetingStatus.recorded ||
          meeting.textRevision != 0 ||
          (await repo.segments(meeting.id)).isNotEmpty) {
        return 'جلسه تغییر کرده است؛ صفحه را دوباره باز کنید.';
      }
      final budget = await ref.read(cpuBudgetProvider.future);
      PersianLexicon? lexicon;
      if (language == 'fa') {
        try {
          lexicon = await ref.read(persianLexiconProvider.future);
        } catch (_) {
          // A missing dictionary must not block recovery; the base rules still run.
        }
      }
      final utterances = await recoverTinyAsrWav(
        store,
        meeting.audioPath,
        budget.recognitionThreads,
        pack: spec,
        language: language,
      );
      if (utterances.isEmpty)
        return 'گفتاری پیدا نشد؛ فایل صوتی را پخش و بررسی کنید.';
      final saved = await repo.saveRecoveredTranscript(meeting, [
        for (final item in utterances)
          Segment(
            channel: 0,
            startMs: item.startMs,
            endMs: item.endMs,
            text: language == 'fa'
                ? autoCorrectPersianText(item.text, lexicon: lexicon)
                : item.text,
            timestampSource: TimestampSource.native,
          ),
      ], '${spec.id}|recovery:streaming-pcm16-v1');
      if (!saved) return 'جلسه تغییر کرده است؛ متن موجود دست‌نخورده ماند.';
      ref.invalidate(meetingDetailProvider(meeting.id));
      ref.invalidate(meetingsProvider);
      return 'متن آفلاین ذخیره شد.';
    } catch (_) {
      return recoveryFailure;
    } finally {
      state = null;
    }
  }
}
