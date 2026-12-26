import 'dart:io';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/asr/tinyasr_live_engine_stub.dart'
    if (dart.library.ffi) '../../../core/asr/tinyasr_live_engine.dart';
import '../../../core/db/app_database.dart';
import '../../../core/models/download_manager.dart';
import '../../../core/models/model_catalog.dart';
import '../../../core/models/model_spec.dart';
import '../../../core/providers.dart';

const String kAsrModelSettingKey = 'selected_asr_model';

const String kAsrLanguageSettingKey = 'selected_asr_language';

String _languageKey(ModelSpec pack) => '$kAsrLanguageSettingKey:${pack.id}';

Future<String> readPackLanguage(AppDatabase db, ModelSpec pack) async {
  var stored = await db.getSetting(_languageKey(pack));
  if (stored == null && await db.getSetting(kAsrModelSettingKey) == pack.id) {
    stored = await db.getSetting(kAsrLanguageSettingKey);
  }
  return pack.resolveLanguage(stored)!;
}

Future<void> savePackLanguage(
  AppDatabase db,
  ModelSpec pack,
  String code, {
  ModelItemState? previous,
}) async {
  if (!pack.languages.contains(code)) throw ArgumentError.value(code, 'code');
  await db.setSettings({
    if (previous != null &&
        previous.spec.id != pack.id &&
        previous.language != null)
      _languageKey(previous.spec): previous.language!,
    _languageKey(pack): code,
    kAsrLanguageSettingKey: code,
    kAsrModelSettingKey: pack.id,
  });
}

const tinyAsrInstallFailure =
    'مدل رونویسی بارگذاری نشد (JN-ASR-0004). دوباره تلاش کنید.';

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
    this.engineAvailable = true,
  });

  final List<ModelItemState> items;
  final bool loading;
  final String? installTarget;
  final bool engineAvailable;

  /// True while the one-tap "download, install and activate" run is going.
  final bool installingAll;

  /// The ASR bundle the user activated for transcription.
  ModelItemState? get selectedAsr {
    for (final item in items) {
      if (item.selected && item.spec.kind == ModelKind.asr) return item;
    }
    return null;
  }

  ModelSpec get target =>
      ModelCatalog.tinyAsrById(installTarget) ??
      selectedAsr?.spec ??
      ModelCatalog.tinyAsrEnFa;

  bool complete(ModelSpec pack) => ModelCatalog.requiredFor(pack).every(
    (spec) => items.any((item) => item.spec.id == spec.id && item.installed),
  );

  bool get allInstalled => complete(target);

  bool get ready {
    final active = selectedAsr;
    return engineAvailable &&
        active != null &&
        complete(active.spec) &&
        active.download?.status != DownloadStatus.failed;
  }

  bool get hasFailure => items.any(
    (i) =>
        i.download?.status == DownloadStatus.failed ||
        i.download?.status == DownloadStatus.paused,
  );

  /// Share of the whole bundle already on the phone, from 0 to 1.
  double get progress {
    final required = ModelCatalog.requiredFor(target);
    var total = 0;
    var done = 0;
    for (final i in items) {
      if (!required.contains(i.spec)) continue;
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
  int _revision = 0;

  @override
  ModelsState build() {
    _load();
    return const ModelsState();
  }

  Future<void> _load() async {
    final revision = ++_revision;
    final store = await ref.read(modelStoreProvider.future);
    final db = await ref.read(appDatabaseProvider.future);
    for (final id in ModelCatalog.retiredIds) {
      try {
        await store.deleteById(id);
      } on FileSystemException {
        // A locked retired file must not block model repair.
      }
    }
    var selectedAsr = await db.getSetting(kAsrModelSettingKey);
    if (selectedAsr != null &&
        selectedAsr.isNotEmpty &&
        !ModelCatalog.isTinyAsrId(selectedAsr)) {
      // Shenava (and any other retired model) is no longer supported; clear
      // the selection so the user picks a TinyASR pack.
      selectedAsr = '';
      await db.setSetting(kAsrModelSettingKey, selectedAsr);
    }
    final active = ModelCatalog.tinyAsrById(selectedAsr);
    final selectedLanguage = active == null
        ? null
        : await readPackLanguage(db, active);
    final items = <ModelItemState>[];
    for (final spec in [...ModelCatalog.all, ...ModelCatalog.tinyAsrModels]) {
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
          language: selected
              ? spec.resolveLanguage(selectedLanguage)
              : spec.defaultLanguage,
        ),
      );
    }
    if (revision != _revision || !ref.mounted) return;
    state = ModelsState(
      engineAvailable: hasBundledTinyAsr,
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
      engineAvailable: state.engineAvailable,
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
    if (ModelCatalog.isTinyAsrId(spec.id) &&
        (selectedAsr == null || selectedAsr.isEmpty)) {
      await db.setSetting(kAsrModelSettingKey, spec.id);
    }
    await _load();
  }

  /// Install the selected pipeline without touching the previous model files.
  Future<void> installAll({String? packId}) async {
    if (state.installingAll || state.loading) return;
    final asr = ModelCatalog.tinyAsrById(packId) ?? state.target;
    ++_revision;
    _downloads.clear();
    _cancelInstall = false;
    state = ModelsState(
      items: state.items,
      loading: false,
      engineAvailable: state.engineAvailable,
      installingAll: true,
      installTarget: asr.id,
    );
    try {
      final store = await ref.read(modelStoreProvider.future);
      final db = await ref.read(appDatabaseProvider.future);
      final requiredModels = ModelCatalog.requiredFor(asr);
      for (final spec in requiredModels) {
        if (_cancelInstall) return;
        if (!await store.isInstalled(spec)) {
          if (_cancelInstall) return;
          await download(spec.id);
          if (_downloads.containsKey(spec.id)) return;
          _patchDownload(
            spec.id,
            DownloadState(
              status: DownloadStatus.completed,
              receivedBytes: spec.totalSizeBytes,
              totalBytes: spec.totalSizeBytes,
            ),
          );
        }
        _downloads.remove(spec.id);
      }
      if (_cancelInstall) return;
      final language = await readPackLanguage(db, asr);
      if (!hasBundledTinyAsr ||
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
      await savePackLanguage(db, asr, language, previous: state.selectedAsr);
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
        engineAvailable: state.engineAvailable,
        installTarget: _downloads.isNotEmpty || _cancelInstall ? asr.id : null,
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
        await installAll(packId: spec.id);
        return;
      }
      await db.setSetting(key, modelId);
      await _load();
    }
  }

  /// Switch the language of the active multilingual TinyASR pack.
  Future<void> selectLanguage(String modelId, String language) async {
    final spec = ModelCatalog.tinyAsrById(modelId);
    if (state.installingAll ||
        state.selectedAsr?.spec.id != modelId ||
        spec == null ||
        !spec.languages.contains(language)) {
      return;
    }
    final db = await ref.read(appDatabaseProvider.future);
    if (state.installingAll || state.selectedAsr?.spec.id != modelId) return;
    await savePackLanguage(db, spec, language);
    if (!ref.mounted ||
        state.installingAll ||
        state.selectedAsr?.spec.id != modelId) {
      return;
    }
    // Changing a decoder does not change any files. Avoid rehashing every pack.
    ++_revision;
    state = ModelsState(
      loading: false,
      engineAvailable: state.engineAvailable,
      installTarget: state.installTarget,
      items: [
        for (final item in state.items)
          if (item.spec.id == modelId)
            ModelItemState(
              spec: item.spec,
              installed: item.installed,
              selected: item.selected,
              download: item.download,
              language: language,
            )
          else
            item,
      ],
    );
  }

  Future<void> refresh() async {
    if (!state.loading && !state.installingAll) await _load();
  }
}

final modelsControllerProvider =
    NotifierProvider<ModelsController, ModelsState>(ModelsController.new);
