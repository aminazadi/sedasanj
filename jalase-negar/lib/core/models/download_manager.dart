import 'dart:io';

import 'package:crypto/crypto.dart';
import 'package:dio/dio.dart';

import 'model_spec.dart';
import 'model_store.dart';

final _pathSegment = RegExp(r'^[a-zA-Z0-9][a-zA-Z0-9._-]*$');
final _sha256Hex = RegExp(r'^[0-9a-f]{64}$');

const _integrityError =
    'اعتبار فایل مدل تأیید نشد (JN-MDL-0002). دانلود را دوباره آغاز کنید؛ '
    'اگر خطا تکرار شد با پشتیبانی تماس بگیرید.';

enum DownloadStatus { idle, downloading, paused, completed, failed }

class DownloadState {
  const DownloadState({
    required this.status,
    this.receivedBytes = 0,
    this.totalBytes = 0,
    this.speedBytesPerSecond = 0,
    this.error,
  });

  final DownloadStatus status;
  final int receivedBytes;
  final int totalBytes;
  final int speedBytesPerSecond;
  final String? error;

  double get progress => totalBytes == 0 ? 0 : receivedBytes / totalBytes;

  DownloadState copyWith({
    DownloadStatus? status,
    int? receivedBytes,
    int? totalBytes,
    int? speedBytesPerSecond,
    String? error,
  }) => DownloadState(
    status: status ?? this.status,
    receivedBytes: receivedBytes ?? this.receivedBytes,
    totalBytes: totalBytes ?? this.totalBytes,
    speedBytesPerSecond: speedBytesPerSecond ?? this.speedBytesPerSecond,
    error: error,
  );
}

/// Streams model files to disk with HTTP range resume.
///
/// Files download to `<name>.part` and are renamed once their size matches
/// the spec, so a killed app or dropped connection resumes where it left off
/// instead of restarting a multi-gigabyte pull.
class ModelDownloader {
  ModelDownloader(this._store, {HttpClientAdapter? adapter})
    : _dio = Dio(
        BaseOptions(
          connectTimeout: const Duration(seconds: 30),
          // Large model files can have long quiet periods on mobile networks.
          receiveTimeout: const Duration(minutes: 30),
          followRedirects: true,
          maxRedirects: 8,
        ),
      ) {
    if (adapter != null) _dio.httpClientAdapter = adapter;
  }

  static const Duration _progressInterval = Duration(milliseconds: 300);

  final ModelStore _store;
  final Dio _dio;
  final Map<String, CancelToken> _cancelTokens = {};

  bool isActive(String modelId) => _cancelTokens.containsKey(modelId);

  Future<void> download(
    ModelSpec spec, {
    required void Function(DownloadState state) onState,
  }) async {
    if (isActive(spec.id)) return;
    final cancelToken = CancelToken();
    _cancelTokens[spec.id] = cancelToken;
    final total = spec.totalSizeBytes;
    var currentSpeed = 0;
    var metadataValid = false;
    try {
      if (spec.verifyDownload) {
        if (spec.files.isEmpty ||
            !_pathSegment.hasMatch(spec.id) ||
            spec.id.endsWith('.')) {
          throw const FormatException(_integrityError);
        }
        final names = <String>{};
        for (final file in spec.files) {
          final uri = Uri.tryParse(file.url);
          final payload = file.gzipPayload;
          final artifact = payload == null
              ? file.filename
              : '${file.filename}.gz';
          if (uri == null ||
              uri.scheme != 'https' ||
              uri.origin != 'https://sedasanj.ir' ||
              uri.userInfo.isNotEmpty ||
              uri.hasQuery ||
              uri.hasFragment ||
              uri.path != '/jalase-negar-models/v1/${spec.id}/$artifact' ||
              !_pathSegment.hasMatch(file.filename) ||
              file.filename.toLowerCase().endsWith('.part') ||
              file.filename.endsWith('.') ||
              !names.add(file.filename.toLowerCase()) ||
              file.sizeIsEstimate ||
              file.sizeBytes <= 0 ||
              !_sha256Hex.hasMatch(file.sha256 ?? '') ||
              (payload != null &&
                  (payload.sizeBytes <= 0 ||
                      !_sha256Hex.hasMatch(payload.sha256)))) {
            throw const FormatException(_integrityError);
          }
        }
      } else if (spec.files.any((file) => file.gzipPayload != null)) {
        throw const FormatException(_integrityError);
      }
      metadataValid = true;
      await _store.dirFor(spec).create(recursive: true);
      var completedBytes = 0;
      for (final file in spec.files) {
        if (await _store.hasInstalledFile(spec, file)) {
          completedBytes += file.sizeBytes;
          continue;
        }
        if (spec.verifyDownload) {
          final marker = _store.markerFile(spec);
          if (await marker.exists()) await marker.delete();
        }
        await _downloadFile(
          spec,
          file,
          cancelToken,
          onReceived: (received) => onState(
            DownloadState(
              status: DownloadStatus.downloading,
              receivedBytes: completedBytes + received,
              totalBytes: total,
              speedBytesPerSecond: currentSpeed,
            ),
          ),
          onSpeed: (speed) => currentSpeed = speed,
        );
        completedBytes += file.sizeBytes;
      }
      if (spec.verifyDownload && cancelToken.isCancelled) {
        throw cancelToken.cancelError!;
      }
      await _store.markInstalled(spec);
      onState(
        DownloadState(
          status: DownloadStatus.completed,
          receivedBytes: total,
          totalBytes: total,
          speedBytesPerSecond: 0,
        ),
      );
    } on DioException catch (e) {
      if (CancelToken.isCancel(e)) {
        onState(
          DownloadState(
            status: DownloadStatus.paused,
            receivedBytes: metadataValid ? await _store.bytesOnDisk(spec) : 0,
            totalBytes: total,
            speedBytesPerSecond: currentSpeed,
          ),
        );
      } else {
        onState(
          DownloadState(
            status: DownloadStatus.failed,
            receivedBytes: metadataValid ? await _store.bytesOnDisk(spec) : 0,
            totalBytes: total,
            speedBytesPerSecond: 0,
            error: _dioErrorMessage(e, strict: spec.verifyDownload),
          ),
        );
      }
    } catch (e) {
      onState(
        DownloadState(
          status: DownloadStatus.failed,
          receivedBytes: metadataValid ? await _store.bytesOnDisk(spec) : 0,
          totalBytes: total,
          speedBytesPerSecond: 0,
          error: e.toString(),
        ),
      );
    } finally {
      _cancelTokens.remove(spec.id);
    }
  }

  String _dioErrorMessage(DioException e, {required bool strict}) {
    final status = e.response?.statusCode;
    if (status == 404) {
      return 'فایل مدل در مسیر دانلود پیدا نشد (JN-MDL-0001). '
          'دوباره تلاش کنید و در صورت تکرار با پشتیبانی تماس بگیرید.';
    }
    if (strict && status != null && status >= 300 && status < 400) {
      return _integrityError;
    }
    return e.message ?? e.toString();
  }

  Future<void> _downloadFile(
    ModelSpec spec,
    ModelFileSpec file,
    CancelToken cancelToken, {
    required void Function(int receivedBytes) onReceived,
    required void Function(int speedBytesPerSecond) onSpeed,
  }) async {
    final part = File(_store.partPath(spec, file));
    var resumeFrom = await part.exists() ? await part.length() : 0;
    final strict = spec.verifyDownload;
    if (!file.sizeIsEstimate &&
        (resumeFrom > file.sizeBytes ||
            (strict && resumeFrom == file.sizeBytes))) {
      await part.delete();
      resumeFrom = 0;
    }

    var upstream = false;
    Future<Response<ResponseBody>> request({
      Uri? source,
    }) => _dio.get<ResponseBody>(
      source?.toString() ?? file.url,
      options: Options(
        responseType: ResponseType.stream,
        followRedirects: source == null && !strict && file.upstreamUrl == null,
        validateStatus: source == null
            ? null
            : (status) => status != null && status >= 200 && status < 400,
        headers: {
          if (strict || source != null) 'accept-encoding': 'identity',
          if (source == null && resumeFrom > 0) 'range': 'bytes=$resumeFrom-',
        },
      ),
      cancelToken: cancelToken,
    );
    Future<Response<ResponseBody>> mirror() async {
      try {
        return await request();
      } on DioException catch (e) {
        // A stale range can be rejected with HTTP 416. Retry once from zero.
        if (e.response?.statusCode != 416 || resumeFrom == 0) rethrow;
        if (await part.exists()) await part.delete();
        resumeFrom = 0;
        return request();
      }
    }

    Response<ResponseBody> response;
    try {
      response = await mirror();
    } on DioException catch (e) {
      final url = file.upstreamUrl;
      if (e.response?.statusCode != 404 || url == null) rethrow;
      if (!_sha256Hex.hasMatch(file.sha256 ?? '') || file.sizeBytes <= 0) {
        throw const FormatException(_integrityError);
      }
      upstream = true;
      resumeFrom = 0;
      try {
        response = await _requestUpstream(
          Uri.parse(url),
          (uri) => request(source: uri),
        );
      } on DioException catch (error) {
        if (CancelToken.isCancel(error)) rethrow;
        throw const FormatException(
          'دریافت مدل از منبع اصلی ممکن نشد (JN-MDL-0001). اتصال را بررسی و دوباره تلاش کنید.',
        );
      }
    }

    final download = upstream ? File('${part.path}.upstream') : part;
    try {
      if (strict || upstream) {
        final status = response.statusCode;
        final encoding = response.headers.value('content-encoding');
        if ((encoding != null && encoding != 'identity') ||
            (status != 200 &&
                !(status == 206 &&
                    resumeFrom > 0 &&
                    response.headers.value('content-range') ==
                        'bytes $resumeFrom-${file.sizeBytes - 1}/${file.sizeBytes}'))) {
          await response.data!.stream.listen(null).cancel();
          if (await part.exists()) await part.delete();
          throw const FormatException(_integrityError);
        }
      }

      // Server ignored the range request: start over.
      if (resumeFrom > 0 && response.statusCode != 206) {
        await part.delete();
        resumeFrom = 0;
      }

      final sink = download.openWrite(
        mode: resumeFrom > 0 ? FileMode.append : FileMode.write,
      );
      var received = resumeFrom;
      final progressClock = Stopwatch()..start();
      var speedClock = Stopwatch()..start();
      var speedStartBytes = received;
      try {
        await for (final chunk in response.data!.stream) {
          if ((strict || upstream) &&
              received + chunk.length >
                  (file.sizeIsEstimate ? file.sizeBytes * 2 : file.sizeBytes)) {
            throw const FormatException(_integrityError);
          }
          sink.add(chunk);
          received += chunk.length;
          if (speedClock.elapsedMilliseconds >= 800) {
            final seconds = speedClock.elapsedMilliseconds / 1000;
            onSpeed(((received - speedStartBytes) / seconds).round());
            speedStartBytes = received;
            speedClock = Stopwatch()..start();
          }
          if (progressClock.elapsed >= _progressInterval) {
            progressClock.reset();
            onReceived(received);
          }
        }
        onReceived(received);
        final seconds = speedClock.elapsedMilliseconds / 1000;
        if (seconds > 0) {
          onSpeed(((received - speedStartBytes) / seconds).round());
        }
        await sink.flush();
      } finally {
        await sink.close();
      }

      if (strict || upstream) {
        if (!file.sizeIsEstimate && received != file.sizeBytes) {
          throw const FormatException(_integrityError);
        }
        if (!await _matchesHash(download, file)) {
          await download.delete();
          throw const FormatException(_integrityError);
        }
        if (cancelToken.isCancelled) throw cancelToken.cancelError!;
      }
      if (!file.sizeIsEstimate && received != file.sizeBytes) {
        throw Exception(
          'اندازه فایل دانلودشده نادرست است (${file.filename}): '
          '$received از ${file.sizeBytes} بایت',
        );
      }
      final target = _store.filePath(spec, file);
      final payload = file.gzipPayload;
      if (payload == null) {
        await download.rename(target);
      } else {
        await _installGzip(download, target, payload, cancelToken);
      }
    } finally {
      if (upstream && await download.exists()) await download.delete();
    }
  }

  Future<Response<ResponseBody>> _requestUpstream(
    Uri uri,
    Future<Response<ResponseBody>> Function(Uri) request,
  ) async {
    const sourceHosts = {
      'github.com',
      'huggingface.co',
      'raw.githubusercontent.com',
    };
    for (var hop = 0; hop <= 8; hop++) {
      final host = uri.host;
      if (uri.scheme != 'https' ||
          uri.port != 443 ||
          uri.userInfo.isNotEmpty ||
          !(sourceHosts.contains(host) ||
              (hop > 0 &&
                  (host == 'release-assets.githubusercontent.com' ||
                      host == 'cdn-lfs.huggingface.co' ||
                      host.endsWith('.cdn.hf.co') ||
                      host.endsWith('.xethub.hf.co'))))) {
        break;
      }
      final response = await request(uri);
      if (!(const {301, 302, 303, 307, 308}).contains(response.statusCode)) {
        return response;
      }
      await response.data!.stream.listen(null).cancel();
      final location = response.headers.value('location');
      if (location == null || location.isEmpty) break;
      uri = uri.resolve(location);
    }
    throw const FormatException(_integrityError);
  }

  Future<void> _installGzip(
    File part,
    String target,
    ({int sizeBytes, String sha256}) payload,
    CancelToken cancelToken,
  ) async {
    final pending = File('$target.decoded.part');
    try {
      final output = await pending.open(mode: FileMode.write);
      var size = 0;
      try {
        final input = part.openRead().asyncExpand((chunk) async* {
          // Feed small blocks so highly compressed data cannot inflate a whole
          // filesystem read into memory before the size check runs.
          for (var start = 0; start < chunk.length; start += 1024) {
            final end = start + 1024;
            yield chunk.sublist(start, end < chunk.length ? end : chunk.length);
          }
        });
        await for (final block in gzip.decoder.bind(input)) {
          if (cancelToken.isCancelled) throw cancelToken.cancelError!;
          size += block.length;
          if (size > payload.sizeBytes) {
            throw const FormatException(_integrityError);
          }
          await output.writeFrom(block);
        }
        await output.flush();
      } finally {
        await output.close();
      }
      if (size != payload.sizeBytes ||
          (await sha256.bind(pending.openRead()).first).toString() !=
              payload.sha256) {
        throw const FormatException(_integrityError);
      }
      if (cancelToken.isCancelled) throw cancelToken.cancelError!;
      await pending.rename(target);
      await part.delete();
    } on FormatException {
      await part.delete();
      throw const FormatException(_integrityError);
    } finally {
      if (await pending.exists()) await pending.delete();
    }
  }

  Future<bool> _matchesHash(File path, ModelFileSpec spec) async =>
      (await sha256.bind(path.openRead()).first).toString() == spec.sha256;

  void cancel(String modelId) {
    _cancelTokens[modelId]?.cancel();
  }
}
