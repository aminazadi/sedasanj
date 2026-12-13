import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'overlap_planner.dart' show SpeakerTurn;
import 'speaker_labeler.dart' show UtteranceDiarizer;

/// Turns a server-side diarization response (the JSON returned by
/// `POST /v1/audio/diarize` or the platform proxy) into local [SpeakerTurn]s.
///
/// The server reports each turn in milliseconds; we keep the cluster numbers
/// it assigned so the caller can still name them locally. Returns an empty list
/// when the payload has no usable turns, so callers can fall back to the
/// on-device diarizer.
List<SpeakerTurn> parseServerDiarization(Object? payload) {
  if (payload is! Map) return const [];
  final rawSegments = payload['segments'];
  if (rawSegments is! List) return const [];
  final turns = <SpeakerTurn>[];
  for (final item in rawSegments) {
    if (item is! Map) continue;
    final start = _asInt(
      item['start_ms'] ??
          (item['start'] is num ? (item['start'] as num) * 1000 : null),
    );
    final end = _asInt(
      item['end_ms'] ??
          (item['end'] is num ? (item['end'] as num) * 1000 : null),
    );
    final speaker = _asInt(item['speaker_id'] ?? item['speaker']);
    if (start == null || end == null || speaker == null) continue;
    if (end <= start) continue;
    turns.add(SpeakerTurn(startMs: start, endMs: end, speaker: speaker));
  }
  return turns;
}

int? _asInt(Object? value) {
  if (value is int) return value;
  if (value is num) return value.round();
  if (value is String) return int.tryParse(value.trim());
  return null;
}

String? _asString(Object? value) =>
    value is String && value.isNotEmpty ? value : null;

double? _asDouble(Object? value) {
  if (value is num) return value.toDouble();
  if (value is String) return double.tryParse(value.trim());
  return null;
}

Object? _decodeBody(String body) {
  try {
    return jsonDecode(body);
  } catch (_) {
    return null;
  }
}

/// Platform route that starts diarization for a meeting.
///
/// Personal meetings use the stand-alone app routes; organization meetings
/// live in the organization tenant and use the meetings module routes.
/// [assembled] addresses the audio the server already assembled from the
/// uploaded chunks (no WAV upload); otherwise the route accepts the
/// device-recorded WAV.
Uri serverDiarizationEndpoint({
  required String serverUrl,
  required String meetingId,
  required bool organization,
  bool assembled = false,
}) {
  final base = serverUrl.replaceFirst(RegExp(r'/+$'), '');
  final prefix = organization ? '/v1/meetings' : '/v1/jalase-negar/meetings';
  final route = assembled ? 'diarize' : 'diarize/audio';
  return Uri.parse('$base$prefix/$meetingId/$route');
}

/// A diarizer that prefers a server-side result and falls back to an
/// on-device [UtteranceDiarizer] when the server is unavailable or returns
/// no turns.
///
/// The server call is asynchronous, so this is not an [UtteranceDiarizer];
/// callers await [diarize] and pass the resulting turns to the rest of the
/// pipeline. The fallback keeps the app working offline or when the server
/// is busy.
class FallbackDiarizer {
  FallbackDiarizer({required this.server, this.local});

  /// Returns server turns for [samples], or throws when unavailable.
  final Future<List<SpeakerTurn>> Function(Float32List samples) server;

  /// On-device diarizer used when [server] fails or returns nothing.
  final UtteranceDiarizer? local;

  Future<List<SpeakerTurn>> diarize(Float32List samples) async {
    try {
      final turns = await server(samples);
      if (turns.isNotEmpty) return turns;
    } catch (_) {
      // Fall through to the local diarizer.
    }
    final fallback = local;
    if (fallback == null) return const [];
    try {
      return fallback.diarize(samples);
    } catch (_) {
      return const [];
    }
  }
}

/// One HTTP response the diarization client needs.
class DiarizationHttpResponse {
  const DiarizationHttpResponse(this.statusCode, this.body);

  final int statusCode;
  final String body;
}

/// Transport seam so [ServerDiarizationClient] can be unit tested without
/// opening sockets.
abstract interface class DiarizationTransport {
  Future<DiarizationHttpResponse> post(
    Uri url, {
    required Map<String, String> headers,
    required Stream<List<int>> body,
    required int contentLength,
  });

  Future<DiarizationHttpResponse> get(
    Uri url, {
    required Map<String, String> headers,
  });
}

/// Default [DiarizationTransport] over `dart:io`.
class IoDiarizationTransport implements DiarizationTransport {
  @override
  Future<DiarizationHttpResponse> post(
    Uri url, {
    required Map<String, String> headers,
    required Stream<List<int>> body,
    required int contentLength,
  }) async {
    final client = HttpClient()
      ..connectionTimeout = const Duration(seconds: 15);
    try {
      final request = await client.postUrl(url);
      headers.forEach(request.headers.set);
      request.headers.contentLength = contentLength;
      await request.addStream(body);
      return await _read(request);
    } finally {
      client.close(force: true);
    }
  }

  @override
  Future<DiarizationHttpResponse> get(
    Uri url, {
    required Map<String, String> headers,
  }) async {
    final client = HttpClient()
      ..connectionTimeout = const Duration(seconds: 15);
    try {
      return await (() async {
        final request = await client.getUrl(url);
        headers.forEach(request.headers.set);
        return _read(request);
      })().timeout(const Duration(seconds: 30));
    } finally {
      client.close(force: true);
    }
  }

  Future<DiarizationHttpResponse> _read(HttpClientRequest request) async {
    final response = await request.close();
    final body = await response.transform(utf8.decoder).join();
    return DiarizationHttpResponse(response.statusCode, body);
  }
}

/// The task aiservice queued for a meeting's audio.
class ServerDiarizationTask {
  const ServerDiarizationTask({
    required this.taskId,
    this.statusUrl,
    this.turns = const [],
  });

  final String taskId;

  /// Platform route to poll; already resolved against the submit endpoint.
  final Uri? statusUrl;

  /// Turns returned with the accepted response, if the server was synchronous.
  final List<SpeakerTurn> turns;

  bool get hasTurns => turns.isNotEmpty;
}

/// A diarization task already queued on the server for a meeting, stored on
/// the phone so a closed app polls it instead of sending the audio again.
class SavedDiarizationTask {
  const SavedDiarizationTask({
    required this.taskId,
    required this.statusUrl,
    required this.remoteMeetingId,
    required this.savedAt,
  });

  final String taskId;

  /// Absolute platform route to poll for the result.
  final String statusUrl;

  /// The server meeting the task was created for.
  final String remoteMeetingId;

  final DateTime savedAt;

  /// Older tasks are assumed gone from the server queue.
  static const maxAge = Duration(hours: 6);

  bool isFresh(DateTime now) {
    final age = now.difference(savedAt);
    return !age.isNegative && age < maxAge;
  }

  /// A task is only polled for the same server meeting and server origin it
  /// was created for, so a stored URL never carries a key to another server.
  bool belongsTo({required String remoteMeetingId, required Uri serverUrl}) {
    if (this.remoteMeetingId != remoteMeetingId) return false;
    final url = Uri.tryParse(statusUrl);
    return url != null &&
        url.hasScheme &&
        url.scheme == serverUrl.scheme &&
        url.host == serverUrl.host &&
        url.port == serverUrl.port;
  }

  ServerDiarizationTask toTask() =>
      ServerDiarizationTask(taskId: taskId, statusUrl: Uri.parse(statusUrl));

  Map<String, Object?> toJson() => {
    'task_id': taskId,
    'status_url': statusUrl,
    'remote_meeting_id': remoteMeetingId,
    'saved_at': savedAt.millisecondsSinceEpoch,
  };

  /// Null for missing or corrupt stored data; the caller then starts anew.
  static SavedDiarizationTask? fromJson(String raw) {
    try {
      final decoded = jsonDecode(raw);
      if (decoded is! Map) return null;
      final statusUrl = _asString(decoded['status_url']);
      final remoteMeetingId = _asString(decoded['remote_meeting_id']);
      final savedAt = decoded['saved_at'];
      if (statusUrl == null || remoteMeetingId == null || savedAt is! int) {
        return null;
      }
      return SavedDiarizationTask(
        taskId: _asString(decoded['task_id']) ?? '',
        statusUrl: statusUrl,
        remoteMeetingId: remoteMeetingId,
        savedAt: DateTime.fromMillisecondsSinceEpoch(savedAt),
      );
    } catch (_) {
      return null;
    }
  }
}

/// Client for the server-side diarization endpoint and its polling route.
///
/// `submit` uploads the WAV once; `wait` polls until the task finishes and
/// returns its segments. Completion is reported by the presence of
/// `segments`, which the platform proxy attaches once aiservice succeeds.
class ServerDiarizationClient {
  ServerDiarizationClient({
    this.userAgent = 'jalase-negar',
    DiarizationTransport? transport,
  }) : _transport = transport ?? IoDiarizationTransport();

  final String userAgent;
  final DiarizationTransport _transport;

  Future<ServerDiarizationTask> submit({
    required Uri endpoint,
    required String apiKey,
    required File audioFile,
    int? numSpeakers,
  }) async {
    final boundary = '----jalase-${DateTime.now().microsecondsSinceEpoch}';
    final (head, tail) = _multipartEdges(boundary, audioFile, numSpeakers);
    final response = await _transport.post(
      endpoint,
      headers: {
        ..._headers(apiKey),
        'Content-Type': 'multipart/form-data; boundary=$boundary',
      },
      contentLength: head.length + await audioFile.length() + tail.length,
      body: _audioBody(head, audioFile, tail),
    );
    return _taskFromResponse(response, endpoint);
  }

  /// Starts diarization on the audio the server already has, so a meeting
  /// whose chunks are uploaded is never sent over the network twice.
  Future<ServerDiarizationTask> submitAssembled({
    required Uri endpoint,
    required String apiKey,
  }) async {
    final response = await _transport.post(
      endpoint,
      headers: _headers(apiKey),
      contentLength: 0,
      body: const Stream<List<int>>.empty(),
    );
    return _taskFromResponse(response, endpoint);
  }

  ServerDiarizationTask _taskFromResponse(
    DiarizationHttpResponse response,
    Uri endpoint,
  ) {
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw HttpException(
        'diarize failed: HTTP ${response.statusCode}',
        uri: endpoint,
      );
    }
    final decoded = _decodeBody(response.body);
    final taskId = decoded is Map ? _asString(decoded['task_id']) ?? '' : '';
    final statusPath = decoded is Map ? _asString(decoded['status_url']) : null;
    final statusUrl = statusPath == null ? null : endpoint.resolve(statusPath);
    if (statusUrl != null && statusUrl.origin != endpoint.origin) {
      throw const FormatException('invalid_diarization_status_origin');
    }
    return ServerDiarizationTask(
      taskId: taskId,
      statusUrl: statusUrl,
      turns: parseServerDiarization(decoded),
    );
  }

  Future<List<SpeakerTurn>> wait(
    ServerDiarizationTask task, {
    required String apiKey,
    Duration interval = const Duration(seconds: 2),
    Duration timeout = const Duration(minutes: 30),
    void Function(double fraction)? onProgress,
  }) async {
    if (task.hasTurns) return task.turns;
    final statusUrl = task.statusUrl;
    if (statusUrl == null) return const [];
    final deadline = DateTime.now().add(timeout);
    var transientFailures = 0;
    while (DateTime.now().isBefore(deadline)) {
      final response = await _transport.get(
        statusUrl,
        headers: _headers(apiKey),
      );
      if (response.statusCode == 404) return const [];
      if (const {429, 502, 503, 504}.contains(response.statusCode) &&
          transientFailures < 3) {
        transientFailures++;
        await Future<void>.delayed(interval * transientFailures);
        continue;
      }
      if (response.statusCode != 200) {
        throw HttpException(
          'diarize status failed: HTTP ${response.statusCode}',
          uri: statusUrl,
        );
      }
      transientFailures = 0;
      final decoded = _decodeBody(response.body);
      final fraction = decoded is Map ? _asDouble(decoded['progress']) : null;
      if (fraction != null && fraction.isFinite) {
        onProgress?.call(fraction.clamp(0.0, 1.0));
      }
      final turns = parseServerDiarization(decoded);
      if (turns.isNotEmpty) return turns;
      final status = decoded is Map ? _asString(decoded['status']) : null;
      if (status == 'failed' || status == 'cancelled') {
        throw HttpException('diarize task $status', uri: statusUrl);
      }
      if (status == 'succeeded' || status == 'partially_succeeded') {
        return const [];
      }
      await Future<void>.delayed(interval);
    }
    throw TimeoutException('diarize task timed out', timeout);
  }

  /// Submits and waits in one call; returns empty when the server has no
  /// usable turns so the caller can fall back to the on-device diarizer.
  Future<List<SpeakerTurn>> diarize({
    required Uri endpoint,
    required String apiKey,
    required File audioFile,
    int? numSpeakers,
    Duration interval = const Duration(seconds: 2),
    Duration timeout = const Duration(minutes: 30),
  }) async {
    final task = await submit(
      endpoint: endpoint,
      apiKey: apiKey,
      audioFile: audioFile,
      numSpeakers: numSpeakers,
    );
    if (task.hasTurns) return task.turns;
    return wait(task, apiKey: apiKey, interval: interval, timeout: timeout);
  }

  Map<String, String> _headers(String apiKey) => {
    'Authorization': 'Bearer $apiKey',
    'User-Agent': userAgent,
  };

  Stream<List<int>> _audioBody(
    List<int> head,
    File file,
    List<int> tail,
  ) async* {
    yield head;
    yield* file.openRead();
    yield tail;
  }

  (List<int>, List<int>) _multipartEdges(
    String boundary,
    File file,
    int? numSpeakers,
  ) {
    final rawName = file.uri.pathSegments.last;
    final filename = rawName.replaceAll(RegExp(r'["\r\n]'), '_');
    final head = utf8.encode(
      '--$boundary\r\n'
      'Content-Disposition: form-data; name="file"; filename="$filename"\r\n'
      'Content-Type: audio/wav\r\n\r\n',
    );
    final tail = StringBuffer('\r\n');
    if (numSpeakers != null) {
      tail.write(
        '--$boundary\r\n'
        'Content-Disposition: form-data; name="num_speakers"\r\n\r\n'
        '$numSpeakers\r\n',
      );
    }
    tail.write('--$boundary--\r\n');
    return (head, utf8.encode(tail.toString()));
  }
}
