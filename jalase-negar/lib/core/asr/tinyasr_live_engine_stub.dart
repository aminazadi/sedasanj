import '../models/model_spec.dart';
import '../speaker/live_speakers.dart';
import '../models/model_store.dart';
import 'live_asr_engine.dart';

const hasBundledTinyAsr = false;
LiveAsrEngine? buildInstalledTinyAsr(
  ModelStore store,
  int threads, {
  LiveSpeakerConfig? speakers,
  ModelSpec? pack,
  String? language,
}) => null;
Future<bool> canLoadInstalledTinyAsr(
  ModelStore store, {
  ModelSpec? pack,
  String? language,
}) async => false;
Future<List<LiveUtterance>> recoverTinyAsrWav(
  ModelStore store,
  String path,
  int threads, {
  ModelSpec? pack,
  String? language,
}) async => throw UnsupportedError('Offline transcription is unavailable');

const tinyAsrLiveLab = false;
const tinyAsrLiveModelId = 'tinyasr-en-fa-lab-v1';
LiveAsrEngine? buildTinyAsrLiveLab(int threads) => null;
