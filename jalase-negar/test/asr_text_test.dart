import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/asr/transcriber.dart';
import 'package:jalase_negar/core/text/persian_lexicon.dart';

void main() {
  group('normalizePersianAsrText', () {
    test('normalizes Arabic characters without changing words', () {
      expect(
        normalizePersianAsrText('  اين يك متن فارسي است  '),
        'این یک متن فارسی است',
      );
    });

    test('removes combining marks and collapses noisy whitespace', () {
      expect(
        normalizePersianAsrText('سَلام   دنیا\n\n\n  جلسه'),
        'سلام دنیا\n\nجلسه',
      );
    });

    test('keeps an already clean transcript unchanged', () {
      const clean = 'سلام، جلسه از ساعت ۹ شروع شد.';
      expect(normalizePersianAsrText(clean), clean);
    });

    test('drops invisible formatting characters and normalizes spaces', () {
      expect(
        normalizePersianAsrText('س\u200Fلام\u00A0دنیا\u200B'),
        'سلام دنیا',
      );
      expect(normalizePersianAsrText('می\u200C رود'), 'می رود');
    });

    test('fixes punctuation spacing without touching decimals', () {
      expect(normalizePersianAsrText('سلام .دنیا'), 'سلام. دنیا');
      expect(normalizePersianAsrText('عدد ۳.۱۴ است'), 'عدد ۳.۱۴ است');
      expect(normalizePersianAsrText('خوب!!'), 'خوب!');
      expect(normalizePersianAsrText('ادامه...'), 'ادامه…');
    });
  });

  group('autoCorrectPersianText', () {
    test('joins می and نمی to the verb that follows', () {
      expect(autoCorrectPersianText('می شود'), 'می\u200Cشود');
      expect(autoCorrectPersianText('ما نمی توانیم'), 'ما نمی\u200Cتوانیم');
    });

    test('keeps می as a word before a non-verb', () {
      expect(autoCorrectPersianText('می در دست'), 'می در دست');
    });

    test('attaches the plural suffix', () {
      expect(autoCorrectPersianText('کتاب ها'), 'کتاب\u200Cها');
      expect(autoCorrectPersianText('آن های من'), 'آن\u200Cهای من');
    });

    test('is idempotent', () {
      for (final sample in ['می شود', 'کتاب ها', 'سلام .دنیا!!', 'نمی توانیم...']) {
        final once = autoCorrectPersianText(sample);
        expect(autoCorrectPersianText(once), once);
      }
    });
  });

  group('addAsrPreRoll', () {
    test('uses available audio before the detected speech start', () {
      final result = addAsrPreRoll(
        speech: Float32List.fromList([100, 101]),
        speechStartSample: 5,
        availableContext: Float32List.fromList([0, 1, 2, 3, 4, 5, 6]),
        availableContextStartSample: 0,
        preRollSamples: 3,
      );

      expect(result.startSample, 2);
      expect(result.samples.toList(), [2, 3, 4, 100, 101]);
    });

    test('pads with silence when the file starts before pre-roll exists', () {
      final result = addAsrPreRoll(
        speech: Float32List.fromList([10, 11]),
        speechStartSample: 0,
        availableContext: Float32List(0),
        availableContextStartSample: 0,
        preRollSamples: 3,
      );

      expect(result.startSample, 0);
      expect(result.samples.toList(), [0, 0, 0, 10, 11]);
    });

    test('pads only the missing part when bounded history is short', () {
      final result = addAsrPreRoll(
        speech: Float32List.fromList([20, 21]),
        speechStartSample: 7,
        availableContext: Float32List.fromList([4, 5, 6]),
        availableContextStartSample: 4,
        preRollSamples: 5,
      );

      expect(result.startSample, 2);
      expect(result.samples.toList(), [0, 0, 4, 5, 6, 20, 21]);
    });
  });

  test('addAsrContext includes look-ahead audio for full-context CTC', () {
    final result = addAsrContext(
      speech: Float32List.fromList([20, 21]),
      speechStartSample: 3,
      speechEndSample: 5,
      availableContext: Float32List.fromList([0, 1, 2, 3, 4, 5, 6, 7]),
      availableContextStartSample: 0,
      preRollSamples: 2,
      postRollSamples: 2,
    );

    expect(result.startSample, 1);
    expect(result.samples.toList(), [1, 2, 20, 21, 5, 6]);
  });

  group('autoCorrectPersianText with a lexicon', () {
    PersianLexicon lexiconOf(List<String> words) =>
        PersianLexicon.fromSources(affixes: '', dictionary: words.join('\n'));

    test('joins می with the spelling the dictionary knows', () {
      final lexicon = lexiconOf(['می‌روم', 'میشود']);
      expect(autoCorrectPersianText('می روم', lexicon: lexicon), 'می‌روم');
      expect(autoCorrectPersianText('می شود', lexicon: lexicon), 'میشود');
    });

    test('leaves می alone when no joined spelling is known', () {
      final lexicon = lexiconOf(['رفت']);
      expect(autoCorrectPersianText('می رفت', lexicon: lexicon), 'می رفت');
    });

    test('attaches ها only when the dictionary knows the attached form', () {
      final lexicon = lexiconOf(['کتاب‌ها']);
      expect(autoCorrectPersianText('کتاب ها', lexicon: lexicon), 'کتاب‌ها');
      expect(autoCorrectPersianText('برنامه ها', lexicon: lexicon), 'برنامه ها');
    });

    test('repairs a token whose only known spelling differs in the non-joiner', () {
      final lexicon = lexiconOf(['می‌روم']);
      expect(autoCorrectPersianText('میروم', lexicon: lexicon), 'می‌روم');
      final ambiguous = lexiconOf(['می‌روم', 'میروم']);
      expect(autoCorrectPersianText('میروم', lexicon: ambiguous), 'میروم');
    });

    test('merges an enclitic when the dictionary knows the attached form', () {
      final lexicon = lexiconOf(['بزرگ‌تر']);
      expect(autoCorrectPersianText('بزرگ تر', lexicon: lexicon), 'بزرگ‌تر');
    });

    test('is idempotent with a lexicon', () {
      final lexicon = lexiconOf(['می‌روم', 'کتاب‌ها', 'بزرگ‌تر']);
      const sample = 'می روم و کتاب ها را بزرگ تر می‌خوانم';
      final once = autoCorrectPersianText(sample, lexicon: lexicon);
      expect(autoCorrectPersianText(once, lexicon: lexicon), once);
    });
  });
}
