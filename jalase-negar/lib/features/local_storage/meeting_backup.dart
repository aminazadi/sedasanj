import 'dart:convert';
import 'dart:io';

import 'package:crypto/crypto.dart';
import 'package:flutter/services.dart';
import 'package:sqflite/sqflite.dart';
import 'package:uuid/uuid.dart';

import '../../core/db/app_database.dart';
import '../../core/io/app_paths.dart';
import '../meetings/data/meeting.dart';

class BackupProblem implements Exception {
  const BackupProblem(this.code);
  final String code;

  static const invalid = BackupProblem('JN-STG-0001');
  static const account = BackupProblem('JN-STG-0002');
  static const files = BackupProblem('JN-STG-0003');
  static const recording = BackupProblem('JN-STG-0004');
}

typedef BackupScope = ({String account, String origin, String organization});

class MeetingBackup {
  MeetingBackup(this.database, this.paths);

  final Database database;
  final AppPaths paths;

  static const _codec = StandardMessageCodec();
  static const _signature = 'JALASE-NEGAR-BACKUP-1';
  static const _stagingPrefix = '.meeting-restore-';
  static const _journalName = 'promotion.jsonl';
  static const _metadataLimit = 64 * 1024 * 1024;
  static const _bufferSize = 128 * 1024;
  static const _meetingLimit = 100000;
  static const _tables = ['segments', 'meeting_attendees', 'upload_chunks'];
  static final _id = RegExp(
    r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
  );

  String _binding(BackupScope scope) => sha256
      .convert(utf8.encode(jsonEncode([scope.account, scope.origin])))
      .toString();

  String _organizationBinding(BackupScope scope) => scope.organization.isEmpty
      ? ''
      : sha256.convert(utf8.encode(scope.organization)).toString();

  Future<void> write(File destination, BackupScope scope) async {
    final snapshot = await database.transaction((txn) async {
      final rows = await txn.query(
        'meetings',
        where: 'account_id = ?',
        whereArgs: [scope.account],
        limit: _meetingLimit + 1,
      );
      if (rows.length > _meetingLimit) throw BackupProblem.invalid;
      return [for (final row in rows) await _snapshotMeeting(txn, row, scope)];
    });
    final output = await destination.open(mode: FileMode.writeOnly);
    try {
      await _writeMetadata(output, [
        _signature,
        AppDatabase.schemaVersion,
        _binding(scope),
        _organizationBinding(scope),
        snapshot.length,
      ]);
      for (final (metadata, audio) in snapshot) {
        final available = <String, (File, int)>{};
        for (final MapEntry(key: name, value: file) in audio.entries) {
          if (await file.exists()) {
            available[name] = (file, await file.length());
          } else if (name.startsWith('chunk:') &&
              (metadata['upload_chunks'] as List).any(
                (row) =>
                    'chunk:${row['seq']}' == name && row['status'] == 'pending',
              )) {
            throw BackupProblem.files;
          }
        }
        final meeting = Meeting.fromRow(
          metadata['meeting'] as Map<String, Object?>,
        );
        if (!available.containsKey('main') &&
            meeting.remoteMeetingId == null &&
            meeting.workspace != kWorkspaceLocal &&
            meeting.duration > Duration.zero) {
          throw BackupProblem.files;
        }
        await _writeMetadata(output, [
          metadata,
          available.map((name, entry) => MapEntry(name, entry.$2)),
        ]);
        for (final (file, length) in available.values) {
          final input = await file.open();
          try {
            await _transfer(input, output, length, readingBackup: false);
          } finally {
            await input.close();
          }
        }
      }
      await output.flush();
    } finally {
      await output.close();
    }
  }

  Future<(Map<String, Object?>, Map<String, File>)> _snapshotMeeting(
    Transaction txn,
    Map<String, Object?> row,
    BackupScope scope,
  ) async {
    final meeting = Meeting.fromRow(row);
    if (meeting.recordingState != 'finished') throw BackupProblem.recording;
    _checkMeeting(meeting, scope);
    final audio = <String, File>{
      if (meeting.audioPath.isNotEmpty) 'main': File(meeting.audioPath),
      'multi': File(paths.multiChannelWavPath(meeting.id)),
      for (var channel = 0; channel < meeting.channels; channel++)
        'channel:$channel': File(paths.channelWavPath(meeting.id, channel)),
    };
    final metadata = <String, Object?>{
      'meeting': {...row, 'audio_path': ''},
    };
    for (final table in _tables) {
      final rows = await txn.query(
        table,
        where: 'meeting_id = ?',
        whereArgs: [meeting.id],
      );
      metadata[table] = [
        for (final row in rows)
          if (table == 'upload_chunks')
            {...row, 'local_path': ''}
          else if (table == 'segments')
            Map<String, Object?>.of(row)..remove('id')
          else
            row,
      ];
      if (table == 'upload_chunks') {
        for (final row in rows) {
          final path = row['local_path'] as String;
          if (path.isNotEmpty) audio['chunk:${row['seq']}'] = File(path);
        }
      }
    }
    return (metadata, audio);
  }

  void _checkMeeting(Meeting meeting, BackupScope scope) {
    if (!_id.hasMatch(meeting.id) ||
        meeting.channels < 1 ||
        meeting.channels > 64 ||
        meeting.recordingState != 'finished' ||
        !const [
          kWorkspaceLocal,
          kWorkspacePrimary,
          kWorkspaceOrg,
        ].contains(meeting.workspace)) {
      throw BackupProblem.invalid;
    }
    if (meeting.accountId != scope.account ||
        (meeting.remoteMeetingId != null && scope.account.isEmpty)) {
      throw BackupProblem.account;
    }
  }

  Future<int> restore(
    File backup,
    BackupScope scope, {
    Future<void> Function()? beforeCommit,
  }) async {
    await recoverInterruptedRestore();
    final staging = await paths.root.createTemp(_stagingPrefix);
    var preserveJournal = false;
    try {
      final input = await backup.open();
      final restored = <_RestoredMeeting>[];
      try {
        final header = await _readMetadata(input) as List;
        if (header.length != 5 ||
            header[0] != _signature ||
            !const [17, AppDatabase.schemaVersion].contains(header[1])) {
          throw BackupProblem.invalid;
        }
        if (header[2] != _binding(scope)) throw BackupProblem.account;
        final organization = header[3] as String;
        final canSyncOrganization =
            organization.isNotEmpty &&
            organization == _organizationBinding(scope);
        final count = header[4] as int;
        if (count < 0 || count > _meetingLimit) throw BackupProblem.invalid;
        final seen = <String>{};
        for (var index = 0; index < count; index++) {
          final item = await _readMeeting(
            input,
            staging,
            scope,
            canSyncOrganization: canSyncOrganization,
          );
          if (!seen.add(item.id)) throw BackupProblem.invalid;
          restored.add(item);
        }
        if (await input.readByte() != -1) throw BackupProblem.invalid;
      } on TypeError {
        throw BackupProblem.invalid;
      } on ArgumentError {
        throw BackupProblem.invalid;
      } on FormatException {
        throw BackupProblem.invalid;
      } finally {
        await input.close();
      }
      await beforeCommit?.call();
      try {
        return await _commit(restored, staging);
      } catch (_) {
        preserveJournal = true;
        await recoverInterruptedRestore();
        preserveJournal = false;
        rethrow;
      }
    } finally {
      if (!preserveJournal && await staging.exists()) {
        await staging.delete(recursive: true);
      }
    }
  }

  Future<_RestoredMeeting> _readMeeting(
    RandomAccessFile input,
    Directory staging,
    BackupScope scope, {
    required bool canSyncOrganization,
  }) async {
    final entry = await _readMetadata(input) as List;
    if (entry.length != 2) throw BackupProblem.invalid;
    final metadata = Map<String, Object?>.from(entry[0] as Map);
    final row = Map<String, Object?>.from(metadata['meeting'] as Map);
    final meeting = Meeting.fromRow(row);
    _checkMeeting(meeting, scope);
    final id = meeting.id;
    final sizes = Map<String, int>.from(entry[1] as Map);
    if (!sizes.containsKey('main') &&
        meeting.remoteMeetingId == null &&
        meeting.workspace != kWorkspaceLocal &&
        meeting.duration > Duration.zero) {
      throw BackupProblem.invalid;
    }
    final files = <String, (File, File)>{};
    final storageId = const Uuid().v4();
    final destinations = <String, String>{
      'main': paths.recordingPath(storageId),
      'multi': paths.multiChannelWavPath(id),
      for (var channel = 0; channel < meeting.channels; channel++)
        'channel:$channel': paths.channelWavPath(id, channel),
    };
    row['audio_path'] = destinations['main'];
    final organizationIsOffline =
        meeting.workspace == kWorkspaceOrg &&
        (!canSyncOrganization || meeting.destination == null);
    if (organizationIsOffline) {
      row['workspace'] = kWorkspaceLocal;
      row['remote_meeting_id'] = null;
      row['send_text'] = 0;
      row['destination'] = null;
      row['text_sync_pending'] = 0;
      row['audio_retry'] = 0;
    }
    if (organizationIsOffline || row['status'] == 'transcribing') {
      row['status'] = (metadata['segments'] as List).isEmpty
          ? 'recorded'
          : 'transcribed';
    }
    final related = <String, List<Map<String, Object?>>>{};
    for (final table in _tables) {
      related[table] = [
        for (final item in metadata[table] as List)
          Map<String, Object?>.from(item as Map)..['meeting_id'] = id,
      ];
    }
    for (final segment in related['segments']!) {
      segment.remove('id');
    }
    final sequences = <int>{};
    for (final chunk in related['upload_chunks']!) {
      final seq = chunk['seq'] as int;
      if (seq < 0 || !sequences.add(seq)) throw BackupProblem.invalid;
      final key = 'chunk:$seq';
      final path =
          '${paths.meetingChunksDir(id).path}/restored-$storageId-$seq.wav';
      destinations[key] = path;
      chunk['local_path'] = path;
      if (sizes[key] case final size?) {
        if (size != chunk['bytes']) throw BackupProblem.invalid;
      } else if (chunk['status'] == 'pending') {
        throw BackupProblem.invalid;
      }
    }
    for (final MapEntry(key: key, value: length) in sizes.entries) {
      final destination = destinations[key];
      if (destination == null ||
          length < 0 ||
          length > await input.length() - await input.position() - 32) {
        throw BackupProblem.invalid;
      }
      final temporary = File('${staging.path}/$storageId-${files.length}');
      final output = await temporary.open(mode: FileMode.writeOnly);
      try {
        await _transfer(input, output, length, readingBackup: true);
        await output.flush();
      } finally {
        await output.close();
      }
      files[key] = (temporary, File(destination));
    }
    return _RestoredMeeting(id, row, related, files.values.toList());
  }

  Future<int> _commit(List<_RestoredMeeting> meetings, Directory staging) {
    final journal = File('${staging.path}/$_journalName');
    return database.transaction((txn) async {
      var count = 0;
      for (final meeting in meetings) {
        final remote = meeting.row['remote_meeting_id'];
        final existing = await txn.query(
          'meetings',
          columns: ['id'],
          where: remote == null
              ? 'id = ?'
              : 'id = ? OR (remote_meeting_id = ? AND account_id = ? AND workspace = ?)',
          whereArgs: [
            meeting.id,
            if (remote != null) ...[
              remote,
              meeting.row['account_id'],
              meeting.row['workspace'],
            ],
          ],
          limit: 1,
        );
        if (existing.isNotEmpty) continue;
        final canceled = await txn.query(
          'meeting_send_cancellations',
          columns: ['meeting_id'],
          where: 'meeting_id = ?',
          whereArgs: [meeting.id],
          limit: 1,
        );
        if (canceled.isNotEmpty) continue;
        if (remote != null &&
            (await txn.query(
              'server_deletes',
              where: 'remote_meeting_id = ?',
              whereArgs: [remote],
              limit: 1,
            )).isNotEmpty) {
          continue;
        }
        await txn.insert('meetings', meeting.row);
        for (final MapEntry(key: table, value: rows)
            in meeting.related.entries) {
          for (final row in rows) {
            await txn.insert(table, row);
          }
        }
        for (final (source, destination) in meeting.files) {
          await destination.parent.create(recursive: true);
          if (await FileSystemEntity.type(
                destination.path,
                followLinks: false,
              ) !=
              FileSystemEntityType.notFound) {
            throw BackupProblem.files;
          }
          await journal.writeAsString(
            '${jsonEncode([meeting.id, source.uri.pathSegments.last, destination.path.substring(paths.root.path.length + 1)])}\n',
            mode: FileMode.append,
            flush: true,
          );
          await source.rename(destination.path);
        }
        count++;
      }
      return count;
    });
  }

  /// Files are moved before the SQLite commit. A flushed journal lets the
  /// next launch remove files left behind by a killed or interrupted restore.
  Future<void> recoverInterruptedRestore() => database.transaction((txn) async {
    await for (final entity in paths.root.list(followLinks: false)) {
      if (entity is! Directory ||
          !entity.uri.pathSegments
              .where((part) => part.isNotEmpty)
              .last
              .startsWith(_stagingPrefix)) {
        continue;
      }
      final journal = File('${entity.path}/$_journalName');
      if (!await journal.exists()) continue;
      final contents = await journal.readAsString();
      final entries = contents.split('\n');
      // An interrupted append cannot have been followed by the file move.
      for (final entry in entries.take(entries.length - 1)) {
        final decoded = (jsonDecode(entry) as List).cast<String>();
        final id = decoded[0];
        final stagedName = decoded[1];
        final relative = decoded[2];
        final components = relative.split('/');
        if (!_id.hasMatch(id) ||
            stagedName.contains(RegExp(r'[/\\]')) ||
            stagedName == '.' ||
            stagedName == '..' ||
            !const [
              'recordings',
              'derived',
              'chunks',
            ].contains(components.first) ||
            components.length < 2 ||
            components.any(
              (part) => part == '..' || part.contains(RegExp(r'[:\\]')),
            )) {
          throw BackupProblem.invalid;
        }
        if (await File('${entity.path}/$stagedName').exists()) continue;
        final meeting = await txn.query(
          'meetings',
          columns: ['id'],
          where: 'id = ?',
          whereArgs: [id],
          limit: 1,
        );
        if (meeting.isNotEmpty) continue;
        final file = File('${paths.root.path}/$relative');
        if (await file.exists()) await file.delete();
      }
      await entity.delete(recursive: true);
    }
  });

  Future<void> _writeMetadata(RandomAccessFile output, Object data) async {
    final bytes = _codec.encodeMessage(data)!;
    if (bytes.lengthInBytes > _metadataLimit) throw BackupProblem.invalid;
    final payload = bytes.buffer.asUint8List(
      bytes.offsetInBytes,
      bytes.lengthInBytes,
    );
    await output.writeFrom(
      (ByteData(4)..setUint32(0, payload.length)).buffer.asUint8List(),
    );
    await output.writeFrom(payload);
    await output.writeFrom(sha256.convert(payload).bytes);
  }

  Future<Object?> _readMetadata(RandomAccessFile input) async {
    final length = ByteData.sublistView(
      await _readExact(input, 4),
    ).getUint32(0);
    if (length > _metadataLimit) throw BackupProblem.invalid;
    final bytes = await _readExact(input, length);
    await _verify(input, sha256.convert(bytes));
    return _codec.decodeMessage(ByteData.sublistView(bytes));
  }

  Future<Uint8List> _readExact(RandomAccessFile input, int length) async {
    final bytes = await input.read(length);
    if (bytes.length != length) throw BackupProblem.invalid;
    return bytes;
  }

  Future<void> _verify(RandomAccessFile input, Digest digest) async {
    final expected = Digest(await _readExact(input, 32));
    if (expected != digest) throw BackupProblem.invalid;
  }

  Future<void> _transfer(
    RandomAccessFile input,
    RandomAccessFile output,
    int length, {
    required bool readingBackup,
  }) async {
    final result = _DigestSink();
    final hash = sha256.startChunkedConversion(result);
    var remaining = length;
    while (remaining > 0) {
      final bytes = await input.read(
        remaining > _bufferSize ? _bufferSize : remaining,
      );
      if (bytes.isEmpty) {
        throw readingBackup ? BackupProblem.invalid : BackupProblem.files;
      }
      hash.add(bytes);
      await output.writeFrom(bytes);
      remaining -= bytes.length;
    }
    hash.close();
    final digest = result.digest;
    if (readingBackup) {
      await _verify(input, digest);
    } else {
      await output.writeFrom(digest.bytes);
    }
  }
}

class _RestoredMeeting {
  const _RestoredMeeting(this.id, this.row, this.related, this.files);

  final String id;
  final Map<String, Object?> row;
  final Map<String, List<Map<String, Object?>>> related;
  final List<(File, File)> files;
}

class _DigestSink implements Sink<Digest> {
  late Digest digest;

  @override
  void add(Digest value) => digest = value;

  @override
  void close() {}
}
