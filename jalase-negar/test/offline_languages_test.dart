import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/asr/live_asr_engine.dart';
import 'package:jalase_negar/core/models/model_catalog.dart';
import 'package:jalase_negar/features/models/application/models_controller.dart';
import 'package:jalase_negar/features/recording/application/live_transcript_session.dart';

import 'live_transcript_session_test.dart' show FakeEngine, MemoryStore, settle;
import 'people/people_test_support.dart';

void main() {
  test('exact language codes from the pinned native models', () {
    const expected = {
      'en-fa': 'fa en',
      'ar':
          'ar ar-EG ar-Levantine ar-Gulf ar-IQ ar-MA ar-DZ ar-TN ar-LY ar-SD ar-YE ar-MR',
      'tr-az': 'tr az',
      'en-ru-uk': 'en ru uk',
      'uz': 'uz-Latn uz-Latin-Russian uz-Cyrl en',
      'fr-de': 'fr de',
      'en-es-it-pt': 'en es it pt',
      'hi-mr-ur': 'hi hi-Deva mr mr-Deva ur',
      'id-ms': 'id ms',
      'zh': 'zh-Hans zh-Hant',
      'en-km': 'en km',
    };
    expect({
      for (final pack in ModelCatalog.tinyAsrModels)
        pack.files.first.filename.split('.').first: pack.languages.join(' '),
    }, expected);
  });

  test(
    'legacy codes resolve to a single script and selections survive switching packs',
    () async {
      final (db, dir) = await openTestDb();
      addTearDown(() async {
        await db.db.close();
        dir.deleteSync(recursive: true);
      });
      final uz = ModelCatalog.tinyAsrUz;
      final zh = ModelCatalog.tinyAsrZh;
      await db.setSetting(kAsrModelSettingKey, uz.id);
      await db.setSetting(kAsrLanguageSettingKey, 'uz');
      expect(await readPackLanguage(db, uz), 'uz-Latn');
      await db.setSetting(kAsrModelSettingKey, zh.id);
      await db.setSetting(kAsrLanguageSettingKey, 'zh');
      expect(await readPackLanguage(db, zh), 'zh-Hans');
      for (final pack in ModelCatalog.tinyAsrModels) {
        await db.setSetting(kAsrModelSettingKey, pack.id);
        for (final code in pack.languages) {
          await savePackLanguage(db, pack, code);
          expect(await readPackLanguage(db, pack), code);
        }
      }
      for (final pack in ModelCatalog.tinyAsrModels) {
        expect(await readPackLanguage(db, pack), pack.languages.last);
      }
      await expectLater(savePackLanguage(db, zh, 'uz'), throwsArgumentError);
    },
  );

  test('Arabic letters survive live preview and final transcript', () async {
    final engine = FakeEngine();
    final store = MemoryStore();
    final session = LiveTranscriptSession(
      engine: engine,
      store: store,
      meetingId: 'ar',
      modelId: ModelCatalog.tinyAsrAr.id,
      language: 'ar-EG',
    );
    addTearDown(session.dispose);
    await session.start();
    const text = 'كيف يمكنني مساعدتك؟';
    engine.emit(const LivePreview(text));
    await settle();
    expect(session.state.value.lines, [text]);
    engine.emit(const LiveUtterance(startMs: 0, endMs: 500, text: text));
    await settle();
    expect(session.state.value.lines, [text]);
  });
}
