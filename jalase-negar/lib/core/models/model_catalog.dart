import 'model_spec.dart';

/// Static catalog of supported models.
///
/// ASR: only the TinyASR language packs (the engine Telegram uses) are
/// supported. The former Shenava (Sherpa-ONNX RNNT) model is retired. TinyASR
/// packs are listed in [tinyAsrModels] because they are only offered where the
/// native engine is bundled.
/// VAD: Silero VAD used to segment long meeting audio before decoding.
abstract final class ModelCatalog {
  static const String vadModelId = 'silero-vad';

  static const ModelSpec sileroVad = ModelSpec(
    id: vadModelId,
    kind: ModelKind.vad,
    nameFa: 'تشخیص گفتار (Silero VAD)',
    descriptionFa: 'پیش‌نیاز رونویسی؛ صوت طولانی را به قطعه‌های گفتار می‌شکند',
    repoUrl: 'https://github.com/snakers4/silero-vad',
    files: [
      ModelFileSpec(
        url:
            'https://sedasanj.ir/jalase-negar-models/v1/silero-vad/silero_vad.onnx',
        upstreamUrl:
            'https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx',
        filename: 'silero_vad.onnx',
        sizeBytes: 643854,
        sha256:
            '9e2449e1087496d8d4caba907f23e0bd3f78d91fa552479bb9c23ac09cbb1fd6',
      ),
    ],
  );

  static const ModelSpec gtcrnDenoiser = ModelSpec(
    id: 'gtcrn-denoiser',
    kind: ModelKind.denoiser,
    nameFa: 'کاهش نویز (GTCRN)',
    descriptionFa: 'پیش‌پردازش اختیاری برای صدای ضعیف و محیط شلوغ',
    repoUrl: 'https://github.com/k2-fsa/sherpa-onnx',
    files: [
      ModelFileSpec(
        url:
            'https://sedasanj.ir/jalase-negar-models/v1/gtcrn-denoiser/gtcrn_simple.onnx',
        upstreamUrl:
            'https://github.com/k2-fsa/sherpa-onnx/releases/download/speech-enhancement-models/gtcrn_simple.onnx',
        filename: 'gtcrn_simple.onnx',
        sizeBytes: 1700000,
        sizeIsEstimate: true,
        sha256:
            'e77603ac0c23dac3227dd2d7135b3a585cbee2679048aecfa886657d3ae1b534',
      ),
    ],
  );

  /// Version stamped on voiceprints made with [speakerEmbedding]. Bump it when
  /// the file behind the id changes, so old voiceprints are not compared with
  /// embeddings of a different model.
  static const String speakerEmbeddingVersion = '1';

  static const String speakerEmbeddingId = 'campplus-sv-zh-en-16k';

  /// 3D-Speaker CAM++ (Chinese + English training data, Apache-2.0).
  /// ⚠ needs lab confirmation: no Persian benchmark exists for it; accuracy
  /// on Persian speech must be measured before trusting the default
  /// thresholds.
  static const ModelSpec speakerEmbedding = ModelSpec(
    id: speakerEmbeddingId,
    kind: ModelKind.speakerEmbedding,
    nameFa: 'تشخیص گوینده (CAM++)',
    descriptionFa:
        'پیش‌نیاز «افراد و صدا»؛ ردصدا را از گفتار می‌سازد تا گویندگان شناخته شوند',
    repoUrl: 'https://github.com/k2-fsa/sherpa-onnx',
    license: 'Apache-2.0',
    files: [
      ModelFileSpec(
        url:
            'https://sedasanj.ir/jalase-negar-models/v1/campplus-sv-zh-en-16k/speaker_embedding.onnx',
        upstreamUrl:
            'https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx',
        filename: 'speaker_embedding.onnx',
        sizeBytes: 28281164,
        sha256:
            'aa3cfc16963a10586a9393f5035d6d6b57e98d358b347f80c2a30bf4f00ceba2',
      ),
    ],
  );

  /// pyannote segmentation 3.0 (MIT), int8 export by sherpa-onnx.
  static const ModelSpec speakerSegmentation = ModelSpec(
    id: 'pyannote-segmentation-3-0',
    kind: ModelKind.speakerSegmentation,
    nameFa: 'تشخیص هم‌پوشانی گفتار (pyannote)',
    descriptionFa:
        'اختیاری؛ تغییر گوینده و صحبت هم‌زمان دو نفر را در جلسه تشخیص می‌دهد',
    repoUrl: 'https://huggingface.co/pyannote/segmentation-3.0',
    license: 'MIT',
    files: [
      ModelFileSpec(
        url:
            'https://sedasanj.ir/jalase-negar-models/v1/pyannote-segmentation-3-0/model.int8.onnx',
        upstreamUrl:
            'https://huggingface.co/csukuangfj/sherpa-onnx-pyannote-segmentation-3-0/resolve/main/model.int8.onnx',
        filename: 'model.int8.onnx',
        sizeBytes: 1540506,
        sha256:
            'd582f4b4c6b48205de7e0643c57df0df5615a3c176189be3fc461e9d18827b5d',
      ),
    ],
  );

  static const String soundEventsId = 'ced-tiny-audio-tagging-2024-04-19';

  /// CED-tiny audio tagger (AudioSet, 527 classes) converted by sherpa-onnx.
  /// It lets the transcript name laughter, crying, coughs and similar sounds
  /// between square brackets. Optional: without it the transcript is plain
  /// speech.
  /// ⚠ needs lab confirmation: the licence of the Tiny weights is not stated
  /// on the sherpa-onnx repository page (CED-Base is Apache-2.0); read the
  /// upstream licence before a public release.
  static const ModelSpec soundEvents = ModelSpec(
    id: soundEventsId,
    kind: ModelKind.soundEvents,
    nameFa: 'تشخیص صداهای انسانی (CED)',
    descriptionFa:
        'اختیاری؛ خنده، گریه، سرفه و حالت‌های مشابه را در متن بین [ ] می‌نویسد',
    repoUrl:
        'https://huggingface.co/k2-fsa/sherpa-onnx-ced-tiny-audio-tagging-2024-04-19',
    files: [
      ModelFileSpec(
        url:
            'https://sedasanj.ir/jalase-negar-models/v1/ced-tiny-audio-tagging-2024-04-19/model.int8.onnx',
        upstreamUrl:
            'https://huggingface.co/k2-fsa/sherpa-onnx-ced-tiny-audio-tagging-2024-04-19/resolve/main/model.int8.onnx?download=true',
        filename: 'model.int8.onnx',
        sizeBytes: 6133417,
        sha256:
            '73aa22e783115f6a4ae169b36089907e07d0fd44795595eddea9c1bfc74cc945',
      ),
      ModelFileSpec(
        url:
            'https://sedasanj.ir/jalase-negar-models/v1/ced-tiny-audio-tagging-2024-04-19/class_labels_indices.csv',
        upstreamUrl:
            'https://huggingface.co/k2-fsa/sherpa-onnx-ced-tiny-audio-tagging-2024-04-19/resolve/main/class_labels_indices.csv?download=true',
        filename: 'class_labels_indices.csv',
        sizeBytes: 14675,
        sha256:
            'cdd1049833c4b86127c2773ac0d14a2754b6a6d0d1798002ed5c66e699708429',
      ),
    ],
  );

  static const ModelSpec shenavaKoochikRnnt = ModelSpec(
    id: 'shenava-koochik-v1-5-rnnt',
    kind: ModelKind.asr,
    asrArchitecture: AsrArchitecture.transducer,
    nameFa: 'شنوا کوچیک ۱.۵ (Sherpa-ONNX RNNT، ۱۳۷M)',
    descriptionFa:
        'همان مدل پیش‌فرض سرور صداسنج (نسخهٔ INT8 برای پردازنده)؛ پیشنهاد اصلی',
    recommended: true,
    repoUrl:
        'https://huggingface.co/Reza2kn/Shenava-Koochik-v1.5-RNNT-sherpa-onnx',
    files: [
      ModelFileSpec(
        url:
            'https://sedasanj.ir/jalase-negar-models/v1/shenava-koochik-v1-5-rnnt/encoder.int8.onnx',
        upstreamUrl:
            'https://huggingface.co/Reza2kn/Shenava-Koochik-v1.5-RNNT-sherpa-onnx/resolve/main/encoder.int8.onnx?download=true',
        filename: 'encoder.int8.onnx',
        sizeBytes: 131000000,
        sizeIsEstimate: true,
        sha256:
            'b9d975c1af77002f83897017e3adaaa6510148c6ba332df92b8d281369f2fdd3',
      ),
      ModelFileSpec(
        url:
            'https://sedasanj.ir/jalase-negar-models/v1/shenava-koochik-v1-5-rnnt/decoder.int8.onnx',
        upstreamUrl:
            'https://huggingface.co/Reza2kn/Shenava-Koochik-v1.5-RNNT-sherpa-onnx/resolve/main/decoder.int8.onnx?download=true',
        filename: 'decoder.int8.onnx',
        sizeBytes: 3960000,
        sizeIsEstimate: true,
        sha256:
            '0adaad326a536dfbb30c67287e909b4e6f0775fccb8c3ca47270890364824947',
      ),
      ModelFileSpec(
        url:
            'https://sedasanj.ir/jalase-negar-models/v1/shenava-koochik-v1-5-rnnt/joiner.int8.onnx',
        upstreamUrl:
            'https://huggingface.co/Reza2kn/Shenava-Koochik-v1.5-RNNT-sherpa-onnx/resolve/main/joiner.int8.onnx?download=true',
        filename: 'joiner.int8.onnx',
        sizeBytes: 1410000,
        sizeIsEstimate: true,
        sha256:
            'e441ed265c961ff4a2436aa8bc36638e65849445e7a1f65cf263f0c310593dde',
      ),
      ModelFileSpec(
        url:
            'https://sedasanj.ir/jalase-negar-models/v1/shenava-koochik-v1-5-rnnt/tokens.txt',
        upstreamUrl:
            'https://huggingface.co/Reza2kn/Shenava-Koochik-v1.5-RNNT-sherpa-onnx/resolve/main/tokens.txt?download=true',
        filename: 'tokens.txt',
        sizeBytes: 12236,
        sha256:
            '8e192963f6e666dfa5721e5cbd4710bc1ef592460a45f08cefc94b2db16a6954',
      ),
    ],
  );

  // ── TinyASR (the transcription engine Telegram uses) ─────────────────────
  //
  // One bundle per language pack, so a user downloads only the languages they
  // need. Every bundle also carries the shared Silero VAD file. Sizes and
  // SHA-256 pins describe the files served at [_tinyAsrSource] (both the gzip
  // and the unpacked payload); the SedaSanj mirror keeps the same bytes.
  static const _tinyAsrSource =
      'https://raw.githubusercontent.com/dkaraush/tinyasr/5144cc9dc6251fc6f451d59f3431e1664ab07fc3/models';

  static ModelSpec _tinyAsr({
    required String id,
    required String pack,
    required String nameFa,
    required List<String> languages,
    required int sizeBytes,
    required String sha256,
    required int payloadSizeBytes,
    required String payloadSha256,
  }) {
    final mirror = 'https://sedasanj.ir/jalase-negar-models/v1/$id';
    return ModelSpec(
      id: id,
      kind: ModelKind.asr,
      nameFa: nameFa,
      descriptionFa: 'تبدیل صوت به متن به‌صورت آفلاین',
      repoUrl: 'https://github.com/dkaraush/tinyasr',
      license: 'GPL-3.0-or-later',
      verifyDownload: true,
      languages: languages,
      files: [
        ModelFileSpec(
          url: '$mirror/$pack.tzf.gz',
          upstreamUrl: '$_tinyAsrSource/$pack.tzf.gz',
          filename: '$pack.tzf',
          sizeBytes: sizeBytes,
          sha256: sha256,
          gzipPayload: (sizeBytes: payloadSizeBytes, sha256: payloadSha256),
        ),
        ModelFileSpec(
          url: '$mirror/silero_vad.onnx.gz',
          upstreamUrl: '$_tinyAsrSource/silero_vad.onnx.gz',
          filename: 'silero_vad.onnx',
          sizeBytes: 1936861,
          sha256:
              '4f4fd094f7d05a852d037c5c190c91fd2c0b87047f4f788da63ad7322e7fbc13',
          gzipPayload: (
            sizeBytes: 2204103,
            sha256:
                'f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31',
          ),
        ),
      ],
    );
  }

  static final ModelSpec tinyAsrEnFa = _tinyAsr(
    id: 'tinyasr-en-fa-v1',
    pack: 'en-fa',
    nameFa: 'رونویسی فارسی و انگلیسی',
    languages: ['fa', 'en'],
    sizeBytes: 30111631,
    sha256: '026ec5da9f9eede7619f2c18e1fe2766a389dd6368f998572d2edc7cb9e36411',
    payloadSizeBytes: 34619127,
    payloadSha256:
        '35464d05b0f542c898a1194fb7d5abcb99f2743760abcf4dc48934e08a0583c8',
  );

  static final ModelSpec tinyAsrAr = _tinyAsr(
    id: 'tinyasr-ar-v1',
    pack: 'ar',
    nameFa: 'رونویسی عربی',
    languages: [
      'ar',
      'ar-EG',
      'ar-Levantine',
      'ar-Gulf',
      'ar-IQ',
      'ar-MA',
      'ar-DZ',
      'ar-TN',
      'ar-LY',
      'ar-SD',
      'ar-YE',
      'ar-MR',
    ],
    sizeBytes: 31288207,
    sha256: '5fe1ead077de58c3ad899b9ca8f25bf64797872ca8f8a380d41a8ed927e8cbb4',
    payloadSizeBytes: 47732701,
    payloadSha256:
        '9d7104277ee5cb5e6e2b66ad135ea1eea841ea43b1eb4108227e1ad47bcfaf41',
  );

  static final ModelSpec tinyAsrTrAz = _tinyAsr(
    id: 'tinyasr-tr-az-v1',
    pack: 'tr-az',
    nameFa: 'رونویسی ترکی و آذری',
    languages: ['tr', 'az'],
    sizeBytes: 31313514,
    sha256: '84120b4649fa4d0d44888ef149d03cac9e4cdfd895d3dd17739f07cc63c85f67',
    payloadSizeBytes: 37020527,
    payloadSha256:
        '7026d94521e77c9a85daa14a24a5b255cb27fce9455de2bb4d1c92a3ff2cd3e6',
  );

  static final ModelSpec tinyAsrEnRuUk = _tinyAsr(
    id: 'tinyasr-en-ru-uk-v1',
    pack: 'en-ru-uk',
    nameFa: 'رونویسی انگلیسی، روسی و اوکراینی',
    languages: ['en', 'ru', 'uk'],
    sizeBytes: 33400935,
    sha256: '5215d4e6c90b9c119f1267862d83833ba5b6ea9c28c5df4ebefe4265e26f2f53',
    payloadSizeBytes: 38257705,
    payloadSha256:
        '78ab8bfdf294829dcc804ec9403283bb9ce4e69483ea59812c49ea5934b7ee69',
  );

  static final ModelSpec tinyAsrUz = _tinyAsr(
    id: 'tinyasr-uz-v1',
    pack: 'uz',
    nameFa: 'رونویسی ازبکی و انگلیسی',
    languages: ['uz-Latn', 'uz-Latin-Russian', 'uz-Cyrl', 'en'],
    sizeBytes: 34192850,
    sha256: '525696fb30a35ca5adb5615faec55553f451b9c2aa5401b33fa15bec2ae833b6',
    payloadSizeBytes: 39151265,
    payloadSha256:
        '1d792a998e99f902e9fb5222efcbf9c0672bcd933f7b547f796dc5e29586058a',
  );

  static final ModelSpec tinyAsrFrDe = _tinyAsr(
    id: 'tinyasr-fr-de-v1',
    pack: 'fr-de',
    nameFa: 'رونویسی فرانسوی و آلمانی',
    languages: ['fr', 'de'],
    sizeBytes: 32274593,
    sha256: 'bad824503ae2250abab9004e36e863746e540209e01200a2294314e185a6b226',
    payloadSizeBytes: 37013290,
    payloadSha256:
        '18d414e8063fc51930fde88790432d1072043f8a23962c494371471d3cdbb4dc',
  );

  static final ModelSpec tinyAsrEnEsItPt = _tinyAsr(
    id: 'tinyasr-en-es-it-pt-v1',
    pack: 'en-es-it-pt',
    nameFa: 'رونویسی انگلیسی، اسپانیایی، ایتالیایی و پرتغالی',
    languages: ['en', 'es', 'it', 'pt'],
    sizeBytes: 32201841,
    sha256: '7f2dcfcf16abd076769291aff538afa48ae08697c1ec69b90c7b9896f28b2e20',
    payloadSizeBytes: 36923569,
    payloadSha256:
        '93d31b5893148bc52012611ad0075fd84d1b51eee5b32bac8fca39fa1c8afdf3',
  );

  static final ModelSpec tinyAsrHiMrUr = _tinyAsr(
    id: 'tinyasr-hi-mr-ur-v1',
    pack: 'hi-mr-ur',
    nameFa: 'رونویسی هندی، مراتی و اردو',
    languages: ['hi', 'hi-Deva', 'mr', 'mr-Deva', 'ur'],
    sizeBytes: 31845599,
    sha256: '5f537351717b1770462a9d5b5c073e02a8f861b7610afcf517f7b7127cff3840',
    payloadSizeBytes: 42916681,
    payloadSha256:
        '8b936c34c4aa1857425c016e5e304db87419129d3509835fd539ade5ddd4a133',
  );

  static final ModelSpec tinyAsrIdMs = _tinyAsr(
    id: 'tinyasr-id-ms-v1',
    pack: 'id-ms',
    nameFa: 'رونویسی اندونزیایی و مالایی',
    languages: ['id', 'ms'],
    sizeBytes: 31307751,
    sha256: '6182c427226c7ac59e92690fb86cde8414eba8ecb41af1d048bfb19d0e552756',
    payloadSizeBytes: 37020915,
    payloadSha256:
        '6cf71c6dff66da4e56b82cba4aa1b2042674cd3da3ba599e84e9fdf9b3533b3b',
  );

  static final ModelSpec tinyAsrZh = _tinyAsr(
    id: 'tinyasr-zh-v1',
    pack: 'zh',
    nameFa: 'رونویسی چینی',
    languages: ['zh-Hans', 'zh-Hant'],
    sizeBytes: 37248441,
    sha256: '5c381dab6ed388ac485c957835e3fe0d67edaebf00c98163b0666dabab478eea',
    payloadSizeBytes: 49852403,
    payloadSha256:
        '77e634e6b16298862169df056b9f279dc9d4fd13f982eccc4f690c86a35e1bdd',
  );

  static final ModelSpec tinyAsrEnKm = _tinyAsr(
    id: 'tinyasr-en-km-v1',
    pack: 'en-km',
    nameFa: 'رونویسی انگلیسی و خمری',
    languages: ['en', 'km'],
    sizeBytes: 30127841,
    sha256: '3c967ecf85208ef859f8610084df306b844f01a82f072aeda1413f960774d590',
    payloadSizeBytes: 34618350,
    payloadSha256:
        '5ab914b9d8e694ebfbb97483e732b0988ba2921baf4d36ce65f75182ca8d92d1',
  );

  /// Downloadable language packs, Persian first.
  static final List<ModelSpec> tinyAsrModels = [
    tinyAsrEnFa,
    tinyAsrAr,
    tinyAsrTrAz,
    tinyAsrEnRuUk,
    tinyAsrUz,
    tinyAsrFrDe,
    tinyAsrEnEsItPt,
    tinyAsrHiMrUr,
    tinyAsrIdMs,
    tinyAsrZh,
    tinyAsrEnKm,
  ];

  static bool isTinyAsrId(String? id) => tinyAsrModels.any((m) => m.id == id);

  static ModelSpec? tinyAsrById(String? id) {
    for (final model in tinyAsrModels) {
      if (model.id == id) return model;
    }
    return null;
  }

  /// Shenava (Sherpa-ONNX RNNT) is retired: Jalase Negar now uses only the
  /// Telegram TinyASR models for speech recognition.
  static final List<ModelSpec> asrModels = [];

  /// Ids of retired ASR models. Their files are deleted from the phone.
  static const List<String> retiredIds = [
    'shenava-koochik',
    'shenava-rizeh',
    'shenava-rizeh-pizeh',
    'shenava-koochik-v1-5-rnnt',
  ];

  static final List<ModelSpec> speakerModels = [
    speakerEmbedding,
    speakerSegmentation,
  ];

  static List<ModelSpec> requiredFor(ModelSpec pack) => [
    pack,
    sileroVad,
    ...speakerModels,
  ];

  static final List<ModelSpec> all = [
    sileroVad,
    gtcrnDenoiser,
    ...speakerModels,
    soundEvents,
    ...asrModels,
  ];

  static ModelSpec byId(String id) => all.firstWhere(
    (m) => m.id == id,
    orElse: () => tinyAsrModels.firstWhere((m) => m.id == id),
  );
}
