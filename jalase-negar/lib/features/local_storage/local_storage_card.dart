import 'dart:async';
import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:path_provider/path_provider.dart';
import 'package:uuid/uuid.dart';

import '../../app/widgets/ss_widgets.dart';
import '../../core/io/app_paths.dart';
import '../../core/providers.dart';
import '../meetings/application/meeting_providers.dart';
import '../recording/application/recorder_controller.dart';
import '../settings/application/connection_controller.dart';
import 'meeting_backup.dart';
import 'storage_destination.dart';

class LocalStorageCard extends ConsumerStatefulWidget {
  const LocalStorageCard({super.key});

  static bool get supported =>
      !kIsWeb && (Platform.isAndroid || Platform.isIOS || Platform.isWindows);

  @override
  ConsumerState<LocalStorageCard> createState() => _LocalStorageCardState();
}

class _LocalStorageCardState extends ConsumerState<LocalStorageCard> {
  late Future<(StorageDestination?, String?, String)> _settings = _load();
  bool _busy = false;

  Future<(StorageDestination?, String?, String)> _load() async {
    final database = await ref.read(appDatabaseProvider.future);
    return (
      await StorageDestination.load(database),
      await database.getSetting(AppPaths.recordingDirectorySetting),
      database.db.path,
    );
  }

  Future<BackupScope> _scope() async {
    final store = await ref.read(connectionStoreProvider.future);
    final connection = await store.load();
    final organization = connection == null
        ? ''
        : (await store.workspaceCredential(connection, 'org'))?.destination ??
              '';
    return (
      account: connection?.accountId ?? '',
      origin: connection?.serverUrl ?? '',
      organization: organization,
    );
  }

  void _requireIdle() {
    if (ref.read(recorderControllerProvider.notifier).isCapturing) {
      throw BackupProblem.recording;
    }
  }

  Future<void> _run(Future<String?> Function() action) async {
    if (_busy) return;
    setState(() => _busy = true);
    String? message;
    try {
      message = await action();
    } on BackupProblem catch (error) {
      message = switch (error.code) {
        'JN-STG-0001' =>
          'فایل پشتیبان خراب یا ناسازگار است؛ یک نسخهٔ سالم انتخاب کنید.',
        'JN-STG-0002' =>
          'حساب یا سرور فایل با اتصال فعلی یکی نیست؛ با حساب اصلی وارد شوید.',
        'JN-STG-0004' =>
          'یک ضبط هنوز باز است؛ آن را پایان دهید و دوباره تلاش کنید.',
        _ =>
          'فایل جلسه یا مقصد در دسترس نیست؛ پوشه و فایل‌های ضبط را بررسی کنید.',
      };
      message = '$message (${error.code})';
    } on Exception {
      message =
          'عملیات فایل انجام نشد؛ دسترسی پوشه و فضای خالی دستگاه را بررسی کنید. (JN-STG-0003)';
    } finally {
      if (mounted) {
        setState(() => _busy = false);
        if (message != null) {
          ScaffoldMessenger.of(
            context,
          ).showSnackBar(SnackBar(content: Text(message)));
        }
      }
    }
  }

  Future<String?> _pickBackupFolder() async {
    final database = await ref.read(appDatabaseProvider.future);
    final picked = await StorageDestination.pick();
    if (picked == null) return null;
    await picked.save(database);
    if (mounted) setState(() => _settings = _load());
    return 'پوشهٔ پشتیبان ذخیره شد.';
  }

  Future<String?> _setRecordingFolder({bool reset = false}) async {
    final database = await ref.read(appDatabaseProvider.future);
    final folder = reset
        ? ''
        : await StorageDestination.pickRecordingDirectory();
    if (folder == null) return null;
    await database.setSetting(AppPaths.recordingDirectorySetting, folder);
    if (mounted) setState(() => _settings = _load());
    return 'پوشه برای ضبط‌های جدید ذخیره شد.';
  }

  Future<String?> _backup(StorageDestination destination) async {
    _requireIdle();
    final database = await ref.read(appDatabaseProvider.future);
    final paths = await ref.read(appPathsProvider.future);
    final scope = await _scope();
    final temp = await (await getTemporaryDirectory()).createTemp(
      'meeting-backup-',
    );
    try {
      final file = File('${temp.path}/backup.jnbackup');
      await MeetingBackup(database.db, paths).write(file, scope);
      if (!mounted || await _scope() != scope) throw BackupProblem.account;
      final date = DateTime.now().toIso8601String().substring(0, 10);
      await destination.publish(
        file,
        'JalaseNegar-$date-${const Uuid().v4()}.jnbackup',
      );
      return 'نسخهٔ پشتیبان در پوشهٔ انتخابی ذخیره شد.';
    } finally {
      await temp.delete(recursive: true);
    }
  }

  Future<String?> _restore() async {
    _requireIdle();
    final database = await ref.read(appDatabaseProvider.future);
    final paths = await ref.read(appPathsProvider.future);
    final scope = await _scope();
    final picked = await FilePicker.pickFile(type: FileType.any);
    if (picked == null || !mounted) return null;
    final confirm = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('بازیابی جلسه‌ها'),
        content: const Text(
          'جلسه‌های موجود حفظ می‌شوند. ارسال‌های در صف از سر گرفته می‌شوند. اگر اتصال سازمانی بسته در دسترس نباشد، جلسه‌های آن سازمان فقط روی دستگاه بازیابی می‌شوند.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('انصراف'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('بازیابی'),
          ),
        ],
      ),
    );
    if (confirm != true || !mounted) return null;
    final localPath = picked.path;
    Directory? temp;
    try {
      final File file;
      if (localPath != null) {
        file = File(localPath);
      } else {
        temp = await (await getTemporaryDirectory()).createTemp(
          'meeting-import-',
        );
        file = File('${temp.path}/backup.jnbackup');
        final sink = file.openWrite();
        try {
          await sink.addStream(picked.readAsByteStream());
        } finally {
          await sink.close();
        }
      }
      final restored = await MeetingBackup(database.db, paths).restore(
        file,
        scope,
        beforeCommit: () async {
          if (!mounted || await _scope() != scope) throw BackupProblem.account;
          _requireIdle();
        },
      );
      if (mounted && restored > 0) {
        ref.invalidate(meetingsProvider);
        unawaited(ref.read(speakerAnalysisProvider.notifier).kick());
      }
      return restored == 0
          ? 'جلسهٔ جدیدی برای بازیابی پیدا نشد.'
          : '$restored جلسه به این دستگاه اضافه شد.';
    } finally {
      await temp?.delete(recursive: true);
    }
  }

  @override
  Widget build(BuildContext context) => FutureBuilder(
    future: _settings,
    builder: (context, snapshot) {
      final destination = snapshot.data?.$1;
      final recording = snapshot.data?.$2;
      final theme = Theme.of(context);
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (snapshot.hasError)
            const SsCard(
              child: Text(
                'تنظیمات ذخیره‌سازی باز نشد. دوباره این صفحه را باز کنید. (JN-STG-0003)',
              ),
            ),
          SsCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('محل ضبط جلسه‌ها', style: theme.textTheme.titleMedium),
                const SizedBox(height: 12),
                Text(
                  recording == null || recording.isEmpty
                      ? 'پوشهٔ پیش‌فرض برنامه'
                      : recording,
                  textDirection: recording == null || recording.isEmpty
                      ? TextDirection.rtl
                      : TextDirection.ltr,
                ),
                const SizedBox(height: 8),
                const Text('این تنظیم برای ضبط‌های جدید اعمال می‌شود.'),
                const SizedBox(height: 16),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    if (Platform.isWindows)
                      OutlinedButton.icon(
                        onPressed: _busy
                            ? null
                            : () => _run(_setRecordingFolder),
                        icon: const Icon(Icons.folder_open_outlined),
                        label: const Text('انتخاب پوشهٔ ضبط'),
                      ),
                    if (recording != null && recording.isNotEmpty)
                      TextButton(
                        onPressed: _busy
                            ? null
                            : () =>
                                  _run(() => _setRecordingFolder(reset: true)),
                        child: const Text('بازگشت به پوشهٔ پیش‌فرض'),
                      ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          SsCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'پشتیبان‌گیری و بازیابی',
                  style: theme.textTheme.titleMedium,
                ),
                const SizedBox(height: 12),
                Text(
                  destination == null
                      ? 'پوشهٔ پشتیبان انتخاب نشده است.'
                      : 'پوشهٔ پشتیبان: ${destination.label}',
                ),
                const SizedBox(height: 8),
                const Text(
                  'نسخهٔ پشتیبان شامل متن و صوت جلسه‌هاست و تنظیمات، مدل‌ها و همهٔ داده‌های پایگاه داده را شامل نمی‌شود. فایل رمزنگاری نشده است؛ آن را در محل امن نگه دارید.',
                ),
                const SizedBox(height: 16),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    OutlinedButton.icon(
                      onPressed: _busy ? null : () => _run(_pickBackupFolder),
                      icon: const Icon(Icons.folder_open_outlined),
                      label: const Text('انتخاب پوشهٔ پشتیبان'),
                    ),
                    FilledButton.icon(
                      onPressed: _busy || destination == null
                          ? null
                          : () => _run(() => _backup(destination)),
                      icon: const Icon(Icons.backup_outlined),
                      label: const Text('ساخت پشتیبان'),
                    ),
                    OutlinedButton.icon(
                      onPressed: _busy ? null : () => _run(_restore),
                      icon: const Icon(Icons.restore),
                      label: const Text('بازیابی از فایل'),
                    ),
                  ],
                ),
              ],
            ),
          ),
          if (_busy) const LinearProgressIndicator(),
        ],
      );
    },
  );
}
