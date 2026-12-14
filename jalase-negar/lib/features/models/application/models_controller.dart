import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/asr/tinyasr_live_engine_stub.dart'
    if (dart.library.ffi) '../../../core/asr/tinyasr_live_engine.dart';
import '../../../core/models/download_manager.dart';
import '../../../core/models/model_catalog.dart';
import '../../../core/models/model_spec.dart';
import '../../../core/providers.dart';

const String kAsrModelSettingKey = 'selected_asr_model';
const tinyAsrInstallFailure =
    'TinyASR بارگذاری نشد (JN-ASR-0004). دوباره تلاش کنید یا شنوا را فعال کنید.';

class ModelItemState {
  const ModelItemState({
    required this.spec,
    required this.installed,
    required this.selected,
    this.download,
  });

  final ModelSpec spec;
  final bool installed;
  final bool selected;
  final DownloadState? download;
}

class ModelsState {
  const ModelsState({
    this.items = const [],
    this.loading = true,
    this.installingAll = false,
    this.installTarget,
  });

  final List<ModelItemState> items;
  final bool loading;
  final String? installTarget;

  /// True while the one-tap "download, install and activate" run is going.
  final bool installingAll;

  bool get allInstalled =>
      items.isNotEmpty &&
      items.every(
        (i) => i.spec.id == ModelCatalog.tinyAsrEnFa.id || i.installed,
      );

  bool get tinyAsrSelected =>
      items.any((i) => i.spec.id == ModelCatalog.tinyAsrEnFa.id && i.selected);

  bool get offersTinyAsr =>
      hasBundledTinyAsr &&
      items.any((i) => i.spec.id == ModelCatalog.tinyAsrEnFa.id);

  bool get ready => tinyAsrSelected
      ? hasBundledTinyAsr &&
            items.any(
              (i) =>
                  i.selected &&
                  i.spec.id == ModelCatalog.tinyAsrEnFa.id &&
                  i.installed &&
                  i.download?.status != DownloadStatus.failed,
            )
      : items.any(
              (i) =>
                  i.spec.id == ModelCatalog.shenavaKoochikRnnt.id &&
                  i.selected &&
                  i.installed,
            ) &&
            items.any(
              (i) => i.spec.id == ModelCatalog.sileroVad.id && i.installed,
            );

  bool get hasFailure => items.any(
    (i) =>
        i.download?.status == DownloadStatus.failed ||
        i.download?.status == DownloadStatus.paused,
  );

  /// Share of the whole bundle already on the phone, from 0 to 1.
  double get progress {
    var total = 0;
    var done = 0;
    for (final i in items) {
      if (installTarget == ModelCatalog.tinyAsrEnFa.id
          ? i.spec.id != installTarget
          : i.spec.id == ModelCatalog.tinyAsrEnFa.id ||
                ((offersTinyAsr || tinyAsrSelected) &&
                    i.spec.id != ModelCatalog.shenavaKoochikRnnt.id &&
                    i.spec.id != ModelCatalog.sileroVad.id)) {
        continue;
      }
      total += i.spec.totalSizeBytes;
      done += i.installed
          ? i.spec.totalSizeBytes
          : (i.download?.receivedBytes ?? 0);
    }
    return total == 0 ? 0 : (done / total).clamp(0.0, 1.0);
  }

  List<ModelItemState> byKind(ModelKind kind) =>
      items.where((i) => i.spec.kind == kind).toList();
}

class ModelsController extends Notifier<ModelsState> {
  final Map<String, DownloadState> _downloads = {};
  bool _cancelInstall = false;

  @override
  ModelsState build() {
    _load();
    return const ModelsState();
  }

  Future<void> _load() async {
    final store = await ref.read(modelStoreProvider.future);
    final db = await ref.read(appDatabaseProvider.future);
    for (final id in ModelCatalog.retiredIds) {
      await store.deleteById(id);
    }
    var selectedAsr = await db.getSetting(kAsrModelSettingKey);
    if (selectedAsr != null &&
        selectedAsr.isNotEmpty &&
        selectedAsr != ModelCatalog.shenavaKoochikRnnt.id &&
        selectedAsr != ModelCatalog.tinyAsrEnFa.id) {
      // The chosen model was retired; the single remaining model replaces it.
      final installed = await store.isInstalled(
        ModelCatalog.shenavaKoochikRnnt,
      );
      selectedAsr = installed ? ModelCatalog.shenavaKoochikRnnt.id : '';
      await db.setSetting(kAsrModelSettingKey, selectedAsr);
    }
    final items = <ModelItemState>[];
    final offersTiny = hasBundledTinyAsr;
    for (final spec in [
      ...ModelCatalog.all,
      if (offersTiny || selectedAsr == ModelCatalog.tinyAsrEnFa.id)
        ModelCatalog.tinyAsrEnFa,
    ]) {
      final installed = await store.isInstalled(spec);
      final selected = switch (spec.kind) {
        ModelKind.asr => spec.id == selectedAsr,
        ModelKind.vad ||
        ModelKind.denoiser ||
        ModelKind.speakerEmbedding ||
        ModelKind.speakerSegmentation ||
        ModelKind.soundEvents => installed,
      };
      items.add(
        ModelItemState(
          spec: spec,
          installed: installed,
          selected: selected,
          download: _downloads[spec.id],
        ),
      );
    }
    state = ModelsState(
      items: items,
      loading: false,
      installingAll: state.installingAll,
      installTarget: state.installTarget,
    );
  }

  Future<void> download(String modelId) async {
    final spec = ModelCatalog.byId(modelId);
    final starting = DownloadState(
      status: DownloadStatus.downloading,
      totalBytes: spec.totalSizeBytes,
    );
    _downloads[modelId] = starting;
    _patchDownload(modelId, starting);
    try {
      final downloader = await ref.read(modelDownloaderProvider.future);
      await downloader.download(
        spec,
        onState: (downloadState) {
          _downloads[modelId] = downloadState;
          if (downloadState.status == DownloadStatus.completed) {
            _downloads.remove(modelId);
          } else {
            // Keep failed/paused states visible, including the concrete
            // network error, instead of replacing them immediately via _load.
            _patchDownload(modelId, downloadState);
          }
        },
      );
      if (!state.installingAll && !_downloads.containsKey(modelId)) {
        await _onInstalled(spec);
      }
    } catch (e) {
      final failed = DownloadState(
        status: DownloadStatus.failed,
        totalBytes: spec.totalSizeBytes,
        error: e.toString(),
      );
      _downloads[modelId] = failed;
      _patchDownload(modelId, failed);
    }
  }

  void _patchDownload(String modelId, DownloadState download) {
    state = ModelsState(
      loading: state.loading,
      installingAll: state.installingAll,
      installTarget: state.installTarget,
      items: [
        for (final item in state.items)
          item.spec.id == modelId
              ? ModelItemState(
                  spec: item.spec,
                  installed: item.installed,
                  selected: item.selected,
                  download: download,
                )
              : item,
      ],
    );
  }

  Future<void> _onInstalled(ModelSpec spec) async {
    // Auto-select the first installed model of each kind.
    final db = await ref.read(appDatabaseProvider.future);
    final selectedAsr = await db.getSetting(kAsrModelSettingKey);
    if (spec.id == ModelCatalog.shenavaKoochikRnnt.id &&
        (selectedAsr == null || selectedAsr.isEmpty)) {
      await db.setSetting(kAsrModelSettingKey, spec.id);
    }
    await _load();
  }

  /// Install the selected pipeline without touching the previous model files.
  Future<void> installAll({bool? useTinyAsr}) async {
    if (state.installingAll || state.loading) return;
    final useTiny = useTinyAsr ?? hasBundledTinyAsr;
    if (useTiny && !hasBundledTinyAsr) return;
    final asr = useTiny
        ? ModelCatalog.tinyAsrEnFa
        : ModelCatalog.shenavaKoochikRnnt;
    _cancelInstall = false;
    state = ModelsState(
      items: state.items,
      loading: false,
      installingAll: true,
      installTarget: asr.id,
    );
    try {
      final store = await ref.read(modelStoreProvider.future);
      final requiredModels = useTiny
          ? [asr, ...ModelCatalog.speakerModels]
          : hasBundledTinyAsr || state.tinyAsrSelected
          ? [asr, ModelCatalog.sileroVad, ...ModelCatalog.speakerModels]
          : ModelCatalog.all;
      for (final spec in requiredModels) {
        if (_cancelInstall) return;
        if (!await store.isInstalled(spec)) {
          if (_cancelInstall) return;
          await download(spec.id);
          if (_downloads.containsKey(spec.id)) return;
        }
      }
      if (_cancelInstall) return;
      if (useTiny && !await canLoadInstalledTinyAsr(store)) {
        _downloads[asr.id] = const DownloadState(
          status: DownloadStatus.failed,
          error: tinyAsrInstallFailure,
        );
        return;
      }
      if (_cancelInstall) return;
      final db = await ref.read(appDatabaseProvider.future);
      if (_cancelInstall) return;
      await db.setSetting(kAsrModelSettingKey, asr.id);
      _downloads.remove(asr.id);
    } catch (_) {
      _downloads[asr.id] = const DownloadState(
        status: DownloadStatus.failed,
        error: 'فعال‌سازی مدل انجام نشد (JN-ASR-0004). دوباره تلاش کنید.',
      );
    } finally {
      state = ModelsState(
        items: state.items,
        loading: false,
        installingAll: false,
      );
      await _load();
    }
  }

  Future<void> cancelAll() async {
    _cancelInstall = true;
    final downloader = await ref.read(modelDownloaderProvider.future);
    for (final item in state.items) {
      downloader.cancel(item.spec.id);
    }
  }

  Future<void> cancelDownload(String modelId) async {
    final downloader = await ref.read(modelDownloaderProvider.future);
    downloader.cancel(modelId);
  }

  Future<void> delete(String modelId) async {
    final spec = ModelCatalog.byId(modelId);
    final store = await ref.read(modelStoreProvider.future);
    await store.delete(spec);
    final db = await ref.read(appDatabaseProvider.future);
    if (await db.getSetting(kAsrModelSettingKey) == modelId) {
      await db.setSetting(kAsrModelSettingKey, '');
    }
    await _load();
  }

  Future<void> select(String modelId) async {
    final spec = ModelCatalog.byId(modelId);
    final db = await ref.read(appDatabaseProvider.future);
    final key = switch (spec.kind) {
      ModelKind.asr => kAsrModelSettingKey,
      ModelKind.vad ||
      ModelKind.denoiser ||
      ModelKind.speakerEmbedding ||
      ModelKind.speakerSegmentation ||
      ModelKind.soundEvents => null,
    };
    if (key != null) {
      if (spec.id == ModelCatalog.tinyAsrEnFa.id) {
        await installAll(useTinyAsr: true);
        return;
      }
      await db.setSetting(key, modelId);
      await _load();
    }
  }

  Future<void> refresh() => _load();
}

final modelsControllerProvider =
    NotifierProvider<ModelsController, ModelsState>(ModelsController.new);
