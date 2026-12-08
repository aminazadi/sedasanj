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
        : Platform.isWindows
        ? await StorageDestination.pickRecordingDirectory()
        : await _pickPrivateFolder();
    if (folder == null) return null;
    await database.setSetting(AppPaths.recordingDirectorySetting, folder);
    if (mounted) setState(() => _settings = _load());
    return 'پوشه برای ضبط‌های جدید ذخیره شد.';
  }

  Future<String?> _pickPrivateFolder() async {
    final paths = await ref.read(appPathsProvider.future);
    if (!mounted) return null;
    final form = GlobalKey<FormState>();
    String name = '';
    final picked = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('پوشهٔ ضبط در فضای برنامه'),
        content: Form(
          key: form,
          child: TextFormField(
            autofocus: true,
            decoration: const InputDecoration(labelText: 'نام پوشه'),
            onChanged: (value) => name = value.trim(),
            validator: (_) {
              try {
                paths.privateRecordingDirectory(name);
                return null;
              } on ArgumentError {
                return 'نامی تا ۶۰ حرف با حروف، اعداد، فاصله، خط تیره یا زیرخط وارد کنید.';
              }
            },
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('انصراف'),
          ),
          TextButton(
            onPressed: () {
              if (form.currentState!.validate()) Navigator.pop(context, name);
            },
            child: const Text('ذخیره'),
          ),
        ],
      ),
    );
    if (picked != null) {
      await paths.privateRecordingDirectory(picked).create(recursive: true);
    }
    return picked;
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
  Widget build(BuildContext context) => SsCard(
    child: FutureBuilder(
      future: _settings,
      builder: (context, snapshot) {
        final destination = snapshot.data?.$1;
        final recording = snapshot.data?.$2;
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'ذخیره‌سازی و پشتیبان',
              style: Theme.of(context).textTheme.titleMedium,
            ),
            if (snapshot.hasError)
              const Text(
                'تنظیمات ذخیره‌سازی باز نشد. دوباره این صفحه را باز کنید. (JN-STG-0003)',
              ),
            if (snapshot.hasData)
              Text(
                'پایگاه دادهٔ برنامه: ${snapshot.data!.$3}',
                textDirection: TextDirection.rtl,
              ),
            const Text(
              'پایگاه داده در فضای برنامه نگهداری می‌شود و محل آن قابل تغییر نیست.',
            ),
            ...[
              Text(
                recording == null || recording.isEmpty
                    ? 'پوشهٔ ضبط: پیش‌فرض دستگاه'
                    : 'پوشهٔ ضبط‌های جدید: $recording',
              ),
              Wrap(
                children: [
                  TextButton(
                    onPressed: _busy ? null : () => _run(_setRecordingFolder),
                    child: const Text('انتخاب پوشهٔ ضبط'),
                  ),
                  if (recording != null && recording.isNotEmpty)
                    TextButton(
                      onPressed: _busy
                          ? null
                          : () => _run(() => _setRecordingFolder(reset: true)),
                      child: const Text('بازگشت به پوشهٔ پیش‌فرض'),
                    ),
                ],
              ),
            ],
            Text(
              destination == null
                  ? 'پوشهٔ پشتیبان انتخاب نشده است.'
                  : 'پوشهٔ پشتیبان: ${destination.label}',
            ),
            const Text(
              'نسخهٔ پشتیبان شامل متن و صوت جلسه‌هاست و تنظیمات، مدل‌ها و همهٔ داده‌های پایگاه داده را شامل نمی‌شود. فایل رمزنگاری نشده است؛ آن را در محل امن نگه دارید.',
            ),
            Wrap(
              children: [
                TextButton(
                  onPressed: _busy ? null : () => _run(_pickBackupFolder),
                  child: const Text('انتخاب پوشهٔ پشتیبان'),
                ),
                TextButton(
                  onPressed: _busy || destination == null
                      ? null
                      : () => _run(() => _backup(destination)),
                  child: const Text('ساخت پشتیبان'),
                ),
                TextButton(
                  onPressed: _busy ? null : () => _run(_restore),
                  child: const Text('بازیابی از فایل'),
                ),
              ],
            ),
            if (_busy) const LinearProgressIndicator(),
          ],
        );
      },
    ),
  );
}
