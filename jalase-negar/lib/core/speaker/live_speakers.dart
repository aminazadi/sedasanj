import 'package:sherpa_onnx/sherpa_onnx.dart' as sherpa;

import '../../features/people/data/person.dart';
import 'sherpa_speaker.dart';
import 'speaker_labeler.dart';
import 'speaker_matcher.dart';

/// Send only paths and voice data across the isolate boundary.
class LiveSpeakerConfig {
  const LiveSpeakerConfig({
    this.embeddingPath = '',
    this.segmentationPath = '',
    this.enrolled = const [],
    this.threads = 1,
  });

  final String embeddingPath;
  final String segmentationPath;
  final List<Map<String, Object?>> enrolled;
  final int threads;

  /// An empty enrollment list still permits anonymous clustering.
  LiveSpeakers? open({bool bindingsReady = false}) {
    SherpaVoiceEmbedder? embedder;
    SherpaDiarizer? diarizer;
    try {
      if (embeddingPath.isEmpty) return null;
      if (!bindingsReady) sherpa.initBindings();
      embedder = SherpaVoiceEmbedder.tryCreate(
        embeddingPath,
        numThreads: threads,
      );
      if (embedder == null) return null;
      if (segmentationPath.isNotEmpty) {
        diarizer = SherpaDiarizer.tryCreate(
          segmentationModelPath: segmentationPath,
          embeddingModelPath: embeddingPath,
          numThreads: threads,
        );
      }
      return LiveSpeakers._(
        embedder,
        diarizer,
        SpeakerLabeler(
          embedder: embedder,
          diarizer: diarizer,
          matcher: SpeakerMatcher([
            for (final voice in enrolled) EnrolledVoice.fromMap(voice),
          ]),
        ),
      );
    } catch (_) {
      diarizer?.free();
      embedder?.free();
      return null;
    }
  }
}

class LiveSpeakers {
  LiveSpeakers._(this._embedder, this._diarizer, this.labeler);
  final SherpaVoiceEmbedder _embedder;
  final SherpaDiarizer? _diarizer;
  final SpeakerLabeler labeler;

  void free() {
    _diarizer?.free();
    _embedder.free();
  }
}
