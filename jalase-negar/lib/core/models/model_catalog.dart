import 'model_spec.dart';

/// Static catalog of supported models.
///
/// ASR: only the Shenava Koochik v1.5 RNNT (INT8) is offered; it is the one that the SedaSanj platform's aiservice runs on CPU,
/// so a local transcript and a server transcript come from the same weights.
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

  static const _tinyAsrId = 'tinyasr-en-fa-v1';
  static const _tinyAsrMirror =
      'https://sedasanj.ir/jalase-negar-models/v1/$_tinyAsrId';
  static const _tinyAsrSource =
      'https://raw.githubusercontent.com/dkaraush/tinyasr/5144cc9dc6251fc6f451d59f3431e1664ab07fc3/models';

  static const tinyAsrEnFa = ModelSpec(
    id: _tinyAsrId,
    kind: ModelKind.asr,
    nameFa: 'رونویسی فارسی و انگلیسی (TinyASR)',
    descriptionFa: 'رونویسی آفلاین با تشخیص گفتار Silero',
    repoUrl: 'https://github.com/dkaraush/tinyasr',
    license: 'GPL-3.0-or-later',
    verifyDownload: true,
    files: [
      ModelFileSpec(
        url: '$_tinyAsrMirror/en-fa.tzf.gz',
        upstreamUrl: '$_tinyAsrSource/en-fa.tzf.gz',
        filename: 'en-fa.tzf',
        sizeBytes: 30111631,
        sha256:
            '026ec5da9f9eede7619f2c18e1fe2766a389dd6368f998572d2edc7cb9e36411',
        gzipPayload: (
          sizeBytes: 34619127,
          sha256:
              '35464d05b0f542c898a1194fb7d5abcb99f2743760abcf4dc48934e08a0583c8',
        ),
      ),
      ModelFileSpec(
        url: '$_tinyAsrMirror/silero_vad.onnx.gz',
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

  static final List<ModelSpec> asrModels = [shenavaKoochikRnnt];

  /// Ids of retired ASR models. Their files are deleted from the phone.
  static const List<String> retiredIds = [
    'shenava-koochik',
    'shenava-rizeh',
    'shenava-rizeh-pizeh',
  ];

  static final List<ModelSpec> speakerModels = [
    speakerEmbedding,
    speakerSegmentation,
  ];

  static final List<ModelSpec> all = [
    sileroVad,
    gtcrnDenoiser,
    ...speakerModels,
    soundEvents,
    ...asrModels,
  ];

  static ModelSpec byId(String id) =>
      id == _tinyAsrId ? tinyAsrEnFa : all.firstWhere((m) => m.id == id);
}
