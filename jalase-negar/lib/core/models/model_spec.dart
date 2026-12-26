/// What a model is used for in the pipeline.
enum ModelKind {
  asr,
  vad,
  denoiser,

  /// Turns a voice into an embedding (who is speaking).
  speakerEmbedding,

  /// Finds speaker changes and overlapping speech.
  speakerSegmentation,

  /// Names non-speech human sounds (laughter, crying, cough, ...) so the
  /// transcript can write them between square brackets.
  soundEvents,
}

enum AsrArchitecture { nemoCtc, transducer }

/// One downloadable file of a model bundle.
class ModelFileSpec {
  const ModelFileSpec({
    required this.url,
    required this.filename,
    required this.sizeBytes,
    this.sizeIsEstimate = false,
    this.sha256,
    this.upstreamUrl,
    this.gzipPayload,
  });

  final String url;

  /// Fixed public asset in the upstream release; tried only after a mirror 404.
  final String? upstreamUrl;
  final String filename;
  final int sizeBytes;

  /// Lowercase hex SHA-256 of the file, copied from the files the benchmark
  /// used (`docs/asr-benchmark.md`). Only enforced for bundles with [ModelSpec.verifyDownload].
  /// Legacy pins need confirmation against the hosted copies.
  final String? sha256;

  /// When present, the URL serves `<filename>.gz` and [filename] is the
  /// installed name. Size and SHA-256 above describe the compressed bytes.
  final ({int sizeBytes, String sha256})? gzipPayload;

  /// Some upstream release pages do not expose stable byte sizes. Such files
  /// are validated by successful download rather than an invented exact size.
  final bool sizeIsEstimate;
}

/// A downloadable model bundle, referenced by a stable [id].
///
/// Model files are served by SedaSanj; repository links retain attribution.
class ModelSpec {
  const ModelSpec({
    required this.id,
    required this.kind,
    required this.nameFa,
    required this.descriptionFa,
    required this.repoUrl,
    required this.files,
    this.recommended = false,
    this.asrArchitecture = AsrArchitecture.nemoCtc,
    this.license,
    this.verifyDownload = false,
    this.languages = const [],
  });

  final String id;
  final ModelKind kind;
  final String nameFa;
  final String descriptionFa;
  final String repoUrl;
  final List<ModelFileSpec> files;
  final bool recommended;
  final AsrArchitecture asrArchitecture;

  /// SPDX id of the licence, only where the catalog already states it. Null
  /// means "not confirmed", not "unlicensed".
  final String? license;

  /// Requires exact sizes and SHA-256 pins for versioned SedaSanj artifacts.
  final bool verifyDownload;

  /// Language codes a multilingual ASR bundle recognizes (empty when the
  /// model has a single implicit language). The first one is the default.
  final List<String> languages;

  /// The language a new session starts in, or null when the caller should
  /// leave it to the model.
  String? get defaultLanguage => languages.isEmpty ? null : languages.first;

  /// Older settings stored generic language codes instead of writing systems.
  String? resolveLanguage(String? stored) {
    final code = switch (stored) {
      'uz' => 'uz-Latn',
      'zh' => 'zh-Hans',
      _ => stored,
    };
    return languages.contains(code) ? code : defaultLanguage;
  }

  int get totalSizeBytes => files.fold(0, (sum, f) => sum + f.sizeBytes);
}
