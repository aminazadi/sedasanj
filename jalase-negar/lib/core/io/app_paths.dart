import 'dart:io';

import 'package:path_provider/path_provider.dart';

/// Central place for on-disk locations so features never hardcode paths.
class AppPaths {
  AppPaths.at(this.root);

  final Directory root;

  static AppPaths? _instance;

  static Future<AppPaths> instance() async {
    if (_instance != null) return _instance!;
    final docs = await getApplicationDocumentsDirectory();
    final paths = AppPaths.at(docs);
    await paths.recordingsDir.create(recursive: true);
    await paths.chunksDir.create(recursive: true);
    await paths.modelsDir.create(recursive: true);
    await paths.derivedDir.create(recursive: true);
    _instance = paths;
    return paths;
  }

  Directory get recordingsDir => Directory('${root.path}/recordings');

  /// Closed WAV chunks of a meeting, waiting for upload.
  Directory get chunksDir => Directory('${root.path}/chunks');

  Directory meetingChunksDir(String meetingId) =>
      Directory('${chunksDir.path}/$meetingId');

  Directory get modelsDir => Directory('${root.path}/models');

  /// Per-channel WAVs and other regenerable artifacts.
  Directory get derivedDir => Directory('${root.path}/derived');

  static const recordingDirectorySetting = 'meeting_recording_directory';

  String recordingPath(String meetingId, {String? directory}) =>
      '${directory ?? recordingsDir.path}/$meetingId.wav';

  Directory privateRecordingDirectory(String name) {
    final validName = RegExp(r'^[\p{L}\p{M}\p{N}_ -]{1,60}$', unicode: true);
    if (!validName.hasMatch(name) || name.trim() != name) {
      throw ArgumentError('Invalid recording folder name');
    }
    return Directory('${recordingsDir.path}/folder-$name');
  }

  /// Every microphone channel of a multi-microphone recording, interleaved.
  /// The meeting's own WAV stays a mono mix so playback, upload and speaker
  /// analysis keep working unchanged.
  String multiChannelWavPath(String meetingId) =>
      '${derivedDir.path}/$meetingId-all.wav';

  String channelWavPath(String meetingId, int channel) =>
      '${derivedDir.path}/$meetingId-ch$channel.wav';

  Directory modelDir(String modelId) => Directory('${modelsDir.path}/$modelId');
}
