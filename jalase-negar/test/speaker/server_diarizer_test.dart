import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';

import 'package:jalase_negar/core/speaker/overlap_planner.dart';
import 'package:jalase_negar/core/speaker/server_diarizer.dart';
import 'package:jalase_negar/core/speaker/speaker_labeler.dart';

void main() {
  group('parseServerDiarization', () {
    test('maps millisecond segments', () {
      final turns = parseServerDiarization({
        'segments': [
          {'start_ms': 0, 'end_ms': 1000, 'speaker_id': 0},
          {'start': 1.0, 'end': 2.0, 'speaker': 1},
        ],
      });
      expect(turns.length, 2);
      expect(turns[0].startMs, 0);
      expect(turns[0].endMs, 1000);
      expect(turns[0].speaker, 0);
      expect(turns[1].startMs, 1000);
      expect(turns[1].endMs, 2000);
      expect(turns[1].speaker, 1);
    });

    test('returns empty for unusable payloads', () {
      expect(parseServerDiarization(null), isEmpty);
      expect(parseServerDiarization({'segments': []}), isEmpty);
      expect(
        parseServerDiarization({
          'segments': [
            {'start_ms': 0, 'end_ms': 0, 'speaker': 0},
          ],
        }),
        isEmpty,
      );
    });
  });

  group('serverDiarizationEndpoint', () {
    test('personal meetings use the stand-alone app route', () {
      expect(
        serverDiarizationEndpoint(
          serverUrl: 'https://panel.test/',
          meetingId: 'm1',
          organization: false,
        ),
        Uri.parse(
          'https://panel.test/v1/jalase-negar/meetings/m1/diarize/audio',
        ),
      );
    });

    test('organization meetings use the meetings module route', () {
      expect(
        serverDiarizationEndpoint(
          serverUrl: 'https://panel.test',
          meetingId: 'm2',
          organization: true,
        ),
        Uri.parse('https://panel.test/v1/meetings/m2/diarize/audio'),
      );
    });

    test('assembled audio uses the route without a device upload', () {
      expect(
        serverDiarizationEndpoint(
          serverUrl: 'https://panel.test/',
          meetingId: 'm3',
          organization: false,
          assembled: true,
        ),
        Uri.parse('https://panel.test/v1/jalase-negar/meetings/m3/diarize'),
      );
    });
  });

  group('FallbackDiarizer', () {
    test('uses server turns when available', () async {
      final fallback = FallbackDiarizer(
        server: (_) async => [SpeakerTurn(startMs: 0, endMs: 500, speaker: 2)],
        local: null,
      );
      final turns = await fallback.diarize(Float32List(10));
      expect(turns.single.speaker, 2);
    });

    test('falls back to local on server failure', () async {
      final local = _FakeDiarizer();
      final fallback = FallbackDiarizer(
        server: (_) async => throw StateError('boom'),
        local: local,
      );
      final turns = await fallback.diarize(Float32List(10));
      expect(turns.single.speaker, 7);
    });

    test('falls back when server returns empty', () async {
      final local = _FakeDiarizer();
      final fallback = FallbackDiarizer(
        server: (_) async => const [],
        local: local,
      );
      final turns = await fallback.diarize(Float32List(10));
      expect(turns.single.speaker, 7);
    });
  });

  group('ServerDiarizationClient', () {
    late Directory temp;
    late File audio;

    setUp(() {
      temp = Directory.systemTemp.createTempSync('diarizer-test');
      audio = File('${temp.path}/meeting.wav')..writeAsBytesSync([1, 2, 3]);
    });

    tearDown(() => temp.deleteSync(recursive: true));

    test('submits the WAV and resolves the status URL', () async {
      final transport = _FakeTransport(
        postResponse: const DiarizationHttpResponse(
          202,
          '{"task_id":"abc","status":"queued",'
          '"status_url":"/v1/jalase-negar/meetings/m1/diarize/tasks/abc"}',
        ),
      );
      final client = ServerDiarizationClient(transport: transport);
      final task = await client.submit(
        endpoint: Uri.parse(
          'https://panel.test/v1/jalase-negar/meetings/m1/diarize',
        ),
        apiKey: 'secret',
        audioFile: audio,
        numSpeakers: 2,
      );
      expect(task.taskId, 'abc');
      expect(
        task.statusUrl,
        Uri.parse(
          'https://panel.test/v1/jalase-negar/meetings/m1/diarize/tasks/abc',
        ),
      );
      final body = String.fromCharCodes(transport.posts.single.body);
      final contentType = transport.posts.single.headers['Content-Type']!;
      expect(contentType, startsWith('multipart/form-data; boundary='));
      expect(body, startsWith('--${contentType.split('boundary=').last}\r\n'));
      expect(body, contains('filename="meeting.wav"'));
      expect(body, contains('name="num_speakers"'));
      expect(transport.posts.single.headers['Authorization'], 'Bearer secret');
    });

    test('assembled submit sends no audio body', () async {
      final transport = _FakeTransport(
        postResponse: const DiarizationHttpResponse(
          202,
          '{"task_id":"abc","status":"queued"}',
        ),
      );
      final client = ServerDiarizationClient(transport: transport);
      final task = await client.submitAssembled(
        endpoint: Uri.parse(
          'https://panel.test/v1/jalase-negar/meetings/m1/diarize',
        ),
        apiKey: 'secret',
      );
      expect(task.taskId, 'abc');
      expect(transport.posts.single.body, isEmpty);
      expect(transport.posts.single.headers['Authorization'], 'Bearer secret');
      expect(
        transport.posts.single.headers.containsKey('Content-Type'),
        isFalse,
      );
    });

    test('polls until the task reports segments', () async {
      final transport = _FakeTransport(
        get: [
          const DiarizationHttpResponse(200, '{"status":"queued"}'),
          const DiarizationHttpResponse(
            200,
            '{"status":"succeeded","segments":['
            '{"start_ms":0,"end_ms":1200,"speaker_id":0}]}',
          ),
        ],
      );
      final client = ServerDiarizationClient(transport: transport);
      final turns = await client.wait(
        ServerDiarizationTask(
          taskId: 'abc',
          statusUrl: Uri.parse('https://panel.test/tasks/abc'),
        ),
        apiKey: 'secret',
        interval: Duration.zero,
      );
      expect(turns.single.speaker, 0);
      expect(turns.single.endMs, 1200);
      expect(transport.gets.length, 2);
    });

    test('reports the task progress while polling', () async {
      final transport = _FakeTransport(
        get: [
          const DiarizationHttpResponse(
            200,
            '{"status":"running","progress":0.25}',
          ),
          const DiarizationHttpResponse(
            200,
            '{"status":"running","progress":0.75}',
          ),
          const DiarizationHttpResponse(
            200,
            '{"status":"succeeded","segments":['
            '{"start_ms":0,"end_ms":1200,"speaker_id":0}]}',
          ),
        ],
      );
      final client = ServerDiarizationClient(transport: transport);
      final seen = <double>[];
      await client.wait(
        ServerDiarizationTask(
          taskId: 'abc',
          statusUrl: Uri.parse('https://panel.test/tasks/abc'),
        ),
        apiKey: 'secret',
        interval: Duration.zero,
        onProgress: seen.add,
      );
      expect(seen, [0.25, 0.75]);
    });

    test('returns empty when a successful task has no segments', () async {
      final transport = _FakeTransport(
        get: [const DiarizationHttpResponse(200, '{"status":"succeeded"}')],
      );
      final client = ServerDiarizationClient(transport: transport);
      final turns = await client.wait(
        ServerDiarizationTask(
          taskId: 'abc',
          statusUrl: Uri.parse('https://panel.test/tasks/abc'),
        ),
        apiKey: 'secret',
        interval: Duration.zero,
      );
      expect(turns, isEmpty);
    });

    test('throws when the task fails', () async {
      final transport = _FakeTransport(
        get: [const DiarizationHttpResponse(200, '{"status":"failed"}')],
      );
      final client = ServerDiarizationClient(transport: transport);
      await expectLater(
        client.wait(
          ServerDiarizationTask(
            taskId: 'abc',
            statusUrl: Uri.parse('https://panel.test/tasks/abc'),
          ),
          apiKey: 'secret',
          interval: Duration.zero,
        ),
        throwsA(isA<HttpException>()),
      );
    });

    test(
      'diarize returns turns already present in the submit response',
      () async {
        final transport = _FakeTransport(
          postResponse: const DiarizationHttpResponse(
            202,
            '{"task_id":"abc","segments":['
            '{"start_ms":0,"end_ms":900,"speaker_id":3}]}',
          ),
        );
        final client = ServerDiarizationClient(transport: transport);
        final turns = await client.diarize(
          endpoint: Uri.parse('https://panel.test/diarize'),
          apiKey: 'secret',
          audioFile: audio,
          interval: Duration.zero,
        );
        expect(turns.single.speaker, 3);
        expect(transport.gets, isEmpty);
      },
    );
  });
}

class _FakeDiarizer implements UtteranceDiarizer {
  @override
  List<SpeakerTurn> diarize(Float32List samples) => [
    SpeakerTurn(startMs: 0, endMs: 100, speaker: 7),
  ];
}

class _PostedRequest {
  const _PostedRequest(this.url, this.headers, this.body);

  final Uri url;
  final Map<String, String> headers;
  final List<int> body;
}

class _FakeTransport implements DiarizationTransport {
  _FakeTransport({this.postResponse, List<DiarizationHttpResponse>? get})
    : _getResponses = [...?get];

  final DiarizationHttpResponse? postResponse;
  final List<DiarizationHttpResponse> _getResponses;
  final List<_PostedRequest> posts = [];
  final List<Uri> gets = [];

  @override
  Future<DiarizationHttpResponse> post(
    Uri url, {
    required Map<String, String> headers,
    required Stream<List<int>> body,
    required int contentLength,
  }) async {
    final bytes = await body.expand((block) => block).toList();
    expect(bytes.length, contentLength);
    posts.add(_PostedRequest(url, headers, bytes));
    return postResponse ?? const DiarizationHttpResponse(202, '{}');
  }

  @override
  Future<DiarizationHttpResponse> get(
    Uri url, {
    required Map<String, String> headers,
  }) async {
    gets.add(url);
    if (_getResponses.isEmpty) {
      return const DiarizationHttpResponse(200, '{"status":"queued"}');
    }
    return _getResponses.removeAt(0);
  }
}
