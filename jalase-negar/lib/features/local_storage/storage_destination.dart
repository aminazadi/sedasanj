import 'dart:convert';
import 'dart:io';

import 'package:android_file_picker/android_file_picker.dart';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/services.dart';

import '../../core/db/app_database.dart';

class StorageDestination {
  const StorageDestination(this.locator, this.label);

  final String locator;
  final String label;

  static const _channel = MethodChannel('jalase_negar/local_storage');
  static const _backupSetting = 'meeting_backup_destination';

  static Future<StorageDestination?> load(AppDatabase database) async {
    final stored = await database.getSetting(_backupSetting);
    if (stored == null) return null;
    final values = (jsonDecode(stored) as List).cast<String>();
    return StorageDestination(values.first, values.last);
  }

  Future<void> save(AppDatabase database) =>
      database.setSetting(_backupSetting, jsonEncode([locator, label]));

  static Future<StorageDestination?> pick() async {
    if (Platform.isIOS) {
      final result = await _channel.invokeMapMethod<String, String>(
        'pickBackupFolder',
      );
      if (result == null) return null;
      return StorageDestination(result['locator']!, result['label']!);
    }
    final uri = await FilePicker.pickDirectory(
      androidOptions: const FilePickerAndroidOptions(
        safOptions: AndroidSAFOptions(
          grant: AndroidSAFGrant.lifetime,
          accessMode: AndroidSAFAccessMode.readWrite,
        ),
      ),
    );
    if (uri == null) return null;
    if (Platform.isAndroid) {
      return StorageDestination(uri.toString(), uri.pathSegments.last);
    }
    final path = uri.toFilePath();
    return StorageDestination(path, path);
  }

  Future<void> publish(File source, String name) async {
    if (Platform.isAndroid || Platform.isIOS) {
      await _channel.invokeMethod<void>('writeBackup', {
        'folder': locator,
        'source': source.path,
        'name': name,
      });
      return;
    }
    final partial = File('$locator/$name.partial');
    final destination = File('$locator/$name');
    try {
      await source.copy(partial.path);
      await partial.rename(destination.path);
    } finally {
      if (await partial.exists()) await partial.delete();
    }
  }

  static Future<String?> pickRecordingDirectory() async {
    final uri = await FilePicker.pickDirectory();
    if (uri == null) return null;
    final folder = Directory.fromUri(uri);
    final managed = await Directory(
      '${folder.path}/JalaseNegar-recordings',
    ).create(recursive: true);
    final probe = await managed.createTemp('.write-test-');
    await probe.delete();
    return managed.path;
  }
}
