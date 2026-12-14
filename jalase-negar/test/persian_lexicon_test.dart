import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/text/persian_lexicon.dart';

const _affixes = '''
FLAG long
PFX pa N 1
PFX pa 0 بی‌/ .
SFX sa N 1
SFX sa 0 م/ .
SFX sd N 3
SFX sd 0 ها/ .
SFX sd 0 های/ .
SFX se N 1
SFX se 0 تر/ [^ا] .
''';

const _dictionary = '''
5
کتاب/sd
خانه/pa
می‌روم
بزرگ/sa
خوب/se
زیبا/se
''';

const _frequencies = '''
کتاب 100
می‌روم 50
بزرگ 10
''';

PersianLexicon _lexicon({
  String affixes = _affixes,
  String dictionary = _dictionary,
  String frequencies = _frequencies,
}) => PersianLexicon.fromSources(
  affixes: affixes,
  dictionary: dictionary,
  frequencies: frequencies,
);

void main() {
  group('PersianLexicon', () {
    test('reads roots and skips the dictionary count line', () {
      expect(_lexicon().rootCount, 6);
    });

    test('accepts a root exactly as written', () {
      final lexicon = _lexicon();
      expect(lexicon.isKnown('کتاب'), isTrue);
      expect(lexicon.isKnown('می‌روم'), isTrue);
      expect(lexicon.isKnown('ناشناخته'), isFalse);
    });

    test('accepts one known suffix or prefix on a flagged root', () {
      final lexicon = _lexicon();
      expect(lexicon.isKnown('کتاب‌ها'), isTrue);
      expect(lexicon.isKnown('کتاب‌های'), isTrue);
      expect(lexicon.isKnown('بزرگم'), isTrue);
      expect(lexicon.isKnown('بی‌خانه'), isTrue);
      // «م» belongs to «بزرگ» (flag sa), not to «کتاب» (flag sd).
      expect(lexicon.isKnown('کتابم'), isFalse);
    });

    test('honours the affix condition', () {
      final lexicon = _lexicon();
      expect(lexicon.isKnown('خوبتر'), isTrue);
      // «زیبا» ends with «ا», which the rule excludes.
      expect(lexicon.isKnown('زیباتر'), isFalse);
    });

    test('supports short flags when the file has no FLAG line', () {
      final lexicon = _lexicon(
        affixes: 'SFX a Y 1\nSFX a 0 ها/ .\n',
        dictionary: '1\nکتاب/a\n',
        frequencies: '',
      );
      expect(lexicon.isKnown('کتاب‌ها'), isTrue);
    });

    test('ranks one-edit suggestions by frequency', () {
      final lexicon = _lexicon();
      expect(lexicon.suggestions('کتاخ'), contains('کتاب'));
      expect(lexicon.suggestions('کتاب'), isEmpty, reason: 'known word');
    });

    test('lists the known non-joiner variants of a word', () {
      final lexicon = _lexicon();
      expect(lexicon.knownVariants('کتابها'), ['کتاب‌ها']);
      expect(lexicon.knownVariants('می‌روم'), isEmpty);
    });

    test('reports the frequency of a word and zero otherwise', () {
      final lexicon = _lexicon();
      expect(lexicon.frequencyOf('کتاب'), 100);
      expect(lexicon.frequencyOf('ناشناخته'), 0);
    });
  });
}
