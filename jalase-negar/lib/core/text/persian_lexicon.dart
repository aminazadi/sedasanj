import 'package:flutter/services.dart' show AssetBundle, rootBundle;

/// Persian spelling data behind the autocorrect layer.
///
/// The bundled Hunspell dictionary (Lilak, Apache-2.0) stores roots with
/// flags instead of every inflected form. Expanding them all would cost about
/// a million strings, so a word is accepted when it is a root or when one
/// known affix can be stripped from it. The frequency list (FrequencyWords,
/// MIT) only ranks suggestions and never decides that a word is wrong.
class PersianLexicon {
  PersianLexicon._(
    this._roots,
    this._suffixes,
    this._prefixes,
    this._frequency,
    this._flagLength,
  );

  static const _affixesAsset = 'assets/dictionaries/fa_IR.aff';
  static const _dictionaryAsset = 'assets/dictionaries/fa_IR.dic';
  static const _frequencyAsset = 'assets/dictionaries/fa_50k.txt';

  /// Persian letters used when looking for one-edit suggestions.
  static const _alphabet = 'آابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهیءئأإؤاة';

  final Map<String, String> _roots;
  final List<_Affix> _suffixes;
  final List<_Affix> _prefixes;
  final Map<String, int> _frequency;
  final int _flagLength;

  static Future<PersianLexicon> load({AssetBundle? bundle}) async {
    final source = bundle ?? rootBundle;
    return PersianLexicon.fromSources(
      affixes: await source.loadString(_affixesAsset),
      dictionary: await source.loadString(_dictionaryAsset),
      frequencies: await source.loadString(_frequencyAsset),
    );
  }

  /// Parses Hunspell affix/dictionary text plus a `word count` frequency list.
  factory PersianLexicon.fromSources({
    required String affixes,
    required String dictionary,
    String frequencies = '',
  }) {
    var flagLength = 1;
    final suffixes = <_Affix>[];
    final prefixes = <_Affix>[];
    for (final raw in affixes.split('\n')) {
      final line = raw.trim();
      if (line.startsWith('FLAG ')) {
        flagLength = line.substring(5).trim() == 'long' ? 2 : 1;
        continue;
      }
      final parts = line.split(RegExp(r'\s+'));
      if (parts.length < 5 || (parts[0] != 'PFX' && parts[0] != 'SFX')) {
        continue;
      }
      final rule = _Affix.parse(parts, prefix: parts[0] == 'PFX');
      if (rule == null) continue;
      (rule.prefix ? prefixes : suffixes).add(rule);
    }

    final roots = <String, String>{};
    for (final raw in dictionary.split('\n')) {
      final line = raw.trim();
      if (line.isEmpty || line.startsWith('#')) continue;
      final slash = line.indexOf('/');
      final word = _key(slash < 0 ? line : line.substring(0, slash));
      // The first line is only the entry count.
      if (word.isEmpty || RegExp(r'^\d+$').hasMatch(word)) continue;
      roots[word] = slash < 0 ? '' : line.substring(slash + 1);
    }

    final frequency = <String, int>{};
    for (final raw in frequencies.split('\n')) {
      final line = raw.trim();
      if (line.isEmpty) continue;
      final space = line.lastIndexOf(' ');
      final word = _key(space < 0 ? line : line.substring(0, space));
      final count = int.tryParse(space < 0 ? '' : line.substring(space + 1));
      if (word.isNotEmpty && count != null && count > 0) {
        frequency[word] = count;
      }
    }
    return PersianLexicon._(roots, suffixes, prefixes, frequency, flagLength);
  }

  /// Number of stored roots, for diagnostics and tests.
  int get rootCount => _roots.length;

  /// Whether [word] is a dictionary root or one affix away from one.
  bool isKnown(String word) {
    final key = _key(word);
    if (key.isEmpty) return false;
    if (_roots.containsKey(key)) return true;
    for (final rule in _suffixes) {
      if (!key.endsWith(rule.add)) continue;
      final base = key.substring(0, key.length - rule.add.length) + rule.strip;
      // The word may carry a non-joiner right before the suffix even though
      // the rule's added text does not.
      for (final stem in {base, base.replaceFirst(RegExp(r'\u200C+$'), '')}) {
        final condition = rule.condition;
        if (condition != null && !condition.hasMatch(stem)) continue;
        final flags = _roots[stem];
        if (flags != null && _hasFlag(flags, rule.flag)) return true;
      }
    }
    for (final rule in _prefixes) {
      if (!key.startsWith(rule.add)) continue;
      final base = rule.strip + key.substring(rule.add.length);
      for (final stem in {base, base.replaceFirst(RegExp(r'^\u200C+'), '')}) {
        final condition = rule.condition;
        if (condition != null && !condition.hasMatch(stem)) continue;
        final flags = _roots[stem];
        if (flags != null && _hasFlag(flags, rule.flag)) return true;
      }
    }
    return false;
  }

  /// Occurrences in the 50k frequency list; zero for rare or unknown words.
  int frequencyOf(String word) => _frequency[_key(word)] ?? 0;

  /// One-edit neighbours that are known words, most frequent first.
  List<String> suggestions(String word, {int limit = 5}) {
    final key = _key(word);
    if (key.isEmpty || key.length > 24 || isKnown(key)) return const [];
    final candidates = <String>{};
    for (var i = 0; i <= key.length; i++) {
      for (final letter in _alphabet.split('')) {
        candidates.add(key.substring(0, i) + letter + key.substring(i));
      }
    }
    for (var i = 0; i < key.length; i++) {
      candidates.add(key.substring(0, i) + key.substring(i + 1));
      for (final letter in _alphabet.split('')) {
        candidates.add(key.substring(0, i) + letter + key.substring(i + 1));
      }
      if (i + 1 < key.length) {
        candidates.add(
          key.substring(0, i) + key[i + 1] + key[i] + key.substring(i + 2),
        );
      }
    }
    final known = candidates.where(isKnown).toList()
      ..sort((a, b) {
        final byFrequency = frequencyOf(b).compareTo(frequencyOf(a));
        if (byFrequency != 0) return byFrequency;
        final byDistance = (a.length - key.length)
            .abs()
            .compareTo((b.length - key.length).abs());
        return byDistance != 0 ? byDistance : a.compareTo(b);
      });
    return known.take(limit).toList();
  }

  /// Known spellings of [word] that only differ in where the zero-width
  /// non-joiner sits (or whether it is there at all).
  List<String> knownVariants(String word) {
    final key = _key(word);
    final variants = <String>{};
    void add(String value) {
      if (value.isNotEmpty && value != key && isKnown(value)) {
        variants.add(value);
      }
    }

    add(key.replaceAll('\u200C', ''));
    for (var i = 0; i < key.length; i++) {
      if (key[i] == '\u200C') {
        add(key.substring(0, i) + key.substring(i + 1));
      } else if (i > 0 && key[i - 1] != '\u200C') {
        add('${key.substring(0, i)}\u200C${key.substring(i)}');
      }
    }
    return variants.toList()
      ..sort((a, b) {
        final byFrequency = frequencyOf(b).compareTo(frequencyOf(a));
        return byFrequency != 0 ? byFrequency : a.compareTo(b);
      });
  }

  bool _hasFlag(String flags, String flag) {
    for (var i = 0; i + _flagLength <= flags.length; i += _flagLength) {
      if (flags.startsWith(flag, i)) return true;
    }
    return false;
  }

  /// Dictionary entries already use Persian letters; this only protects
  /// against Arabic copies and stray tatweel in the source files.
  static String _key(String word) => word
      .replaceAll('ي', 'ی')
      .replaceAll('ى', 'ی')
      .replaceAll('ك', 'ک')
      .replaceAll('\u0640', '')
      .trim();
}

class _Affix {
  const _Affix({
    required this.flag,
    required this.strip,
    required this.add,
    required this.condition,
    required this.prefix,
  });

  final String flag;
  final String strip;
  final String add;
  final RegExp? condition;
  final bool prefix;

  static _Affix? parse(List<String> parts, {required bool prefix}) {
    final add = parts[3].split('/').first;
    if (add.isEmpty) return null;
    RegExp? condition;
    if (parts[4] != '.') {
      try {
        condition = RegExp('(?:${parts[4]})\$');
      } on FormatException {
        return null;
      }
    }
    return _Affix(
      flag: parts[1],
      strip: parts[2] == '0' ? '' : parts[2],
      add: add,
      condition: condition,
      prefix: prefix,
    );
  }
}
