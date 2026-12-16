import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/asr/tinyasr_live_engine_stub.dart'
    if (dart.library.ffi) '../../../core/asr/tinyasr_live_engine.dart';
import '../../../core/db/app_database.dart';
import '../../../core/models/download_manager.dart';
import '../../../core/models/model_catalog.dart';
import '../../../core/models/model_spec.dart';
import '../../../core/providers.dart';

const String kAsrModelSettingKey = 'selected_asr_model';

/// Language chosen inside a multilingual TinyASR pack. A missing or unknown
/// value falls back to the pack's first language.
const String kAsrLanguageSettingKey = 'selected_asr_language';

const tinyAsrInstallFailure =
    'TinyASR بارگذاری نشد (JN-ASR-0004). دوباره تلاش کنید یا شنوا را فعال کنید.';

class ModelItemState {
  const ModelItemState({
    required this.spec,
    required this.installed,
    required this.selected,
    this.download,
    this.language,
  });

  final ModelSpec spec;
  final bool installed;
  final bool selected;
  final DownloadState? download;

  /// Language the active session uses from a multilingual pack.
  final String? language;

  bool get isTinyAsr => ModelCatalog.isTinyAsrId(spec.id);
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

  /// The ASR bundle the user activated for transcription.
  ModelItemState? get selectedAsr {
    for (final item in items) {
      if (item.selected && item.spec.kind == ModelKind.asr) return item;
    }
    return null;
  }

  /// Every non-TinyASR model is installed; TinyASR packs are optional until
  /// one of them is selected.
  bool get allInstalled =>
      items.isNotEmpty && items.every((i) => i.isTinyAsr || i.installed);

  bool get tinyAsrSelected => selectedAsr?.isTinyAsr ?? false;

  bool get offersTinyAsr => hasBundledTinyAsr && items.any((i) => i.isTinyAsr);

  bool get ready {
    final asr = selectedAsr;
    if (asr == null) return false;
    if (asr.isTinyAsr) {
      return hasBundledTinyAsr &&
          asr.installed &&
          asr.download?.status != DownloadStatus.failed;
    }
    return asr.installed &&
        items.any((i) => i.spec.id == ModelCatalog.sileroVad.id && i.installed);
  }

  bool get hasFailure => items.any(
    (i) =>
        i.download?.status == DownloadStatus.failed ||
        i.download?.status == DownloadStatus.paused,
  );

  /// Share of the whole bundle already on the phone, from 0 to 1.
  double get progress {
    final tinyTarget = ModelCatalog.isTinyAsrId(installTarget);
    var total = 0;
    var done = 0;
    for (final i in items) {
      if (tinyTarget ? i.spec.id != installTarget : i.isTinyAsr) continue;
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
        !ModelCatalog.isTinyAsrId(selectedAsr)) {
      // The chosen model was retired; the single remaining model replaces it.
      final installed = await store.isInstalled(
        ModelCatalog.shenavaKoochikRnnt,
      );
      selectedAsr = installed ? ModelCatalog.shenavaKoochikRnnt.id : '';
      await db.setSetting(kAsrModelSettingKey, selectedAsr);
    }
    final selectedLanguage = await db.getSetting(kAsrLanguageSettingKey);
    final selectedTiny = ModelCatalog.tinyAsrById(selectedAsr);
    final items = <ModelItemState>[];
    final offersTiny = hasBundledTinyAsr;
    for (final spec in [
      ...ModelCatalog.all,
      if (offersTiny)
        ...ModelCatalog.tinyAsrModels
      else if (selectedTiny != null)
        selectedTiny,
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
          language: selected && spec.languages.contains(selectedLanguage)
              ? selectedLanguage
              : spec.languages.isEmpty
              ? null
              : spec.defaultLanguage,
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
                  language: item.language,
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

  /// Language a session of [spec] starts in: the stored choice when the pack
  /// has it, else the pack's first language.
  Future<String> _packLanguage(AppDatabase db, ModelSpec spec) async {
    final stored = await db.getSetting(kAsrLanguageSettingKey);
    return spec.languages.contains(stored)
        ? stored!
        : (spec.defaultLanguage ?? '');
  }

  /// Install the selected pipeline without touching the previous model files.
  Future<void> installAll({bool? useTinyAsr, String? packId}) async {
    if (state.installingAll || state.loading) return;
    final useTiny = useTinyAsr ?? hasBundledTinyAsr;
    if (useTiny && !hasBundledTinyAsr) return;
    final asr = useTiny
        ? ModelCatalog.tinyAsrById(packId) ??
              ModelCatalog.tinyAsrById(state.selectedAsr?.spec.id) ??
              ModelCatalog.tinyAsrEnFa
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
      final db = await ref.read(appDatabaseProvider.future);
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
      final language = await _packLanguage(db, asr);
      if (useTiny &&
          !await canLoadInstalledTinyAsr(
            store,
            pack: asr,
            language: language,
          )) {
        _downloads[asr.id] = const DownloadState(
          status: DownloadStatus.failed,
          error: tinyAsrInstallFailure,
        );
        return;
      }
      if (_cancelInstall) return;
      await db.setSetting(kAsrModelSettingKey, asr.id);
      if (asr.languages.isNotEmpty) {
        await db.setSetting(kAsrLanguageSettingKey, language);
      }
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
      if (ModelCatalog.isTinyAsrId(spec.id)) {
        await installAll(useTinyAsr: true, packId: spec.id);
        return;
      }
      await db.setSetting(key, modelId);
      await _load();
    }
  }

  /// Switch the language of the active multilingual TinyASR pack.
  Future<void> selectLanguage(String modelId, String language) async {
    final spec = ModelCatalog.tinyAsrById(modelId);
    if (spec == null || !spec.languages.contains(language)) return;
    final db = await ref.read(appDatabaseProvider.future);
    await db.setSetting(kAsrLanguageSettingKey, language);
    await _load();
  }

  Future<void> refresh() => _load();
}

final modelsControllerProvider =
    NotifierProvider<ModelsController, ModelsState>(ModelsController.new);
