import '../models/model_store.dart';
import 'live_asr_engine.dart';

const hasBundledTinyAsr = false;
LiveAsrEngine? buildInstalledTinyAsr(ModelStore store, int threads) => null;
Future<bool> canLoadInstalledTinyAsr(ModelStore store) async => false;
Future<List<LiveUtterance>> recoverTinyAsrWav(
  ModelStore store, String path, int threads,
) async => throw UnsupportedError('TinyASR is unavailable');

const tinyAsrLiveLab = false;
const tinyAsrLiveModelId = 'tinyasr-en-fa-lab-v1';
LiveAsrEngine? buildTinyAsrLiveLab(int threads) => null;
