import 'dart:io';

import 'package:crypto/crypto.dart';
import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/io/app_paths.dart';
import 'package:jalase_negar/core/models/download_manager.dart';
import 'package:jalase_negar/core/models/model_spec.dart';
import 'package:jalase_negar/core/models/model_store.dart';

class _Adapter implements HttpClientAdapter {
  _Adapter(this.reply);
  final ResponseBody Function(RequestOptions) reply;

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<List<int>>? requestStream,
    Future<void>? cancelFuture,
  ) async => reply(options);

  @override
  void close({bool force = false}) {}
}

void main() {
  const bytes = [1, 2, 3];
  test('repairs one missing file without fetching its valid sibling', () async {
    final root = await Directory.systemTemp.createTemp();
    addTearDown(() => root.delete(recursive: true));
    final store = ModelStore(AppPaths.at(root));
    final spec = ModelSpec(
      id: 'lab-v1',
      kind: ModelKind.asr,
      nameFa: '',
      descriptionFa: '',
      repoUrl: '',
      verifyDownload: true,
      files: [
        for (final name in ['a', 'b'])
          ModelFileSpec(
            filename: name,
            sizeBytes: bytes.length,
            sha256: sha256.convert(bytes).toString(),
            url: 'https://sedasanj.ir/jalase-negar-models/v1/lab-v1/$name',
          ),
      ],
    );
    await store.dirFor(spec).create(recursive: true);
    await File(store.filePath(spec, spec.files.first)).writeAsBytes(bytes);
    await store.markInstalled(spec);
    expect(await store.isInstalled(spec), isFalse);
    final requests = <String>[];
    final downloader = ModelDownloader(
      store,
      adapter: _Adapter((options) {
        requests.add(options.uri.pathSegments.last);
        return ResponseBody.fromBytes(bytes, 200);
      }),
    );
    await downloader.download(spec, onState: (_) {});
    expect(requests, ['b']);
    expect(await store.isInstalled(spec), isTrue);
  });

  for (final status in [404, 500]) {
    for (final badHash in status == 404 ? [false, true] : [false]) {
      test('upstream fallback: mirror $status, bad hash $badHash', () async {
        final root = await Directory.systemTemp.createTemp();
        addTearDown(() => root.delete(recursive: true));
        final store = ModelStore(AppPaths.at(root));
        final file = ModelFileSpec(
          url: 'https://sedasanj.ir/jalase-negar-models/v1/lab-v1/model.onnx',
          upstreamUrl:
              'https://huggingface.co/example/model/resolve/main/model.onnx',
          filename: 'model.onnx',
          sizeBytes: bytes.length,
          sha256: sha256.convert(bytes).toString(),
        );
        final bundle = ModelSpec(
          id: 'lab-v1',
          kind: ModelKind.asr,
          nameFa: '',
          descriptionFa: '',
          repoUrl: '',
          files: [file],
        );
        await store.dirFor(bundle).create(recursive: true);
        final part = File(store.partPath(bundle, file));
        await part.writeAsBytes([9]);
        final hosts = <String>[];
        final downloader = ModelDownloader(
          store,
          adapter: _Adapter((options) {
            hosts.add(options.uri.host);
            expect(options.followRedirects, isFalse);
            expect(options.headers['authorization'], isNull);
            return switch (options.uri.host) {
              'sedasanj.ir' => ResponseBody.fromBytes([], status),
              'huggingface.co' => ResponseBody.fromBytes(
                [],
                302,
                headers: {
                  'location': ['https://us.aws.cdn.hf.co/model'],
                },
              ),
              _ => ResponseBody.fromBytes(badHash ? [3, 2, 1] : bytes, 200),
            };
          }),
        );
        final states = <DownloadState>[];
        await downloader.download(bundle, onState: states.add);
        expect(hosts, [
          'sedasanj.ir',
          if (status == 404) ...['huggingface.co', 'us.aws.cdn.hf.co'],
        ]);
        expect(await part.readAsBytes(), [9]);
        expect(await File('${part.path}.upstream').exists(), isFalse);
        expect(await store.isInstalled(bundle), status == 404 && !badHash);
        if (badHash) expect(states.last.error, contains('JN-MDL-0002'));
      });
    }
  }
  final file = ModelFileSpec(
    url: 'https://sedasanj.ir/jalase-negar-models/v1/lab-v1/model.gz',
    filename: 'model.gz',
    sizeBytes: bytes.length,
    sha256: sha256.convert(bytes).toString(),
  );
  final spec = ModelSpec(
    id: 'lab-v1',
    kind: ModelKind.asr,
    nameFa: '',
    descriptionFa: '',
    repoUrl: '',
    files: [file],
    verifyDownload: true,
  );

  for (final scenario in [
    'resume',
    'bad-range',
    'hash',
    'oversize',
    'redirect',
    'repair',
  ]) {
    test('verified download: $scenario', () async {
      final root = await Directory.systemTemp.createTemp();
      addTearDown(() => root.delete(recursive: true));
      final store = ModelStore(AppPaths.at(root));
      await store.dirFor(spec).create(recursive: true);
      final target = File(store.filePath(spec, file));
      final part = File(store.partPath(spec, file));
      final resume = scenario == 'resume' || scenario == 'bad-range';
      if (resume) await part.writeAsBytes([1]);
      if (scenario == 'repair') {
        await target.writeAsBytes([3, 2, 1]);
        await store.markInstalled(spec);
      }
      var calls = 0;
      final downloader = ModelDownloader(
        store,
        adapter: _Adapter((options) {
          calls++;
          expect(options.followRedirects, isFalse);
          expect(options.headers['accept-encoding'], 'identity');
          expect(options.headers['range'], resume ? 'bytes=1-' : isNull);
          return switch (scenario) {
            'resume' => ResponseBody.fromBytes(
              [2, 3],
              206,
              headers: {
                'content-range': ['bytes 1-2/3'],
              },
            ),
            'bad-range' => ResponseBody.fromBytes(
              [2, 3],
              206,
              headers: {
                'content-range': ['bytes 0-1/3'],
              },
            ),
            'hash' => ResponseBody.fromBytes([3, 2, 1], 200),
            'oversize' => ResponseBody.fromBytes([1, 2, 3, 4], 200),
            'redirect' => ResponseBody.fromBytes(
              [],
              302,
              headers: {
                'location': ['https://example.test/other'],
              },
            ),
            _ => ResponseBody.fromBytes(bytes, 200),
          };
        }),
      );
      final states = <DownloadState>[];
      await downloader.download(spec, onState: states.add);
      expect(calls, 1);
      if (scenario == 'resume' || scenario == 'repair') {
        expect(states.last.status, DownloadStatus.completed);
        expect(await target.readAsBytes(), bytes);
        expect(await store.isInstalled(spec), isTrue);
      } else {
        expect(states.last.status, DownloadStatus.failed);
        expect(states.last.error, contains('JN-MDL-0002'));
        expect(await target.exists(), isFalse);
        expect(await store.isInstalled(spec), isFalse);
      }
    });
  }

  for (final scenario in ['valid', 'oversize', 'hash', 'invalid-gzip']) {
    test('verified gzip payload: $scenario', () async {
      final root = await Directory.systemTemp.createTemp();
      addTearDown(() => root.delete(recursive: true));
      final store = ModelStore(AppPaths.at(root));
      final compressed = scenario == 'invalid-gzip'
          ? bytes
          : gzip.encode(bytes);
      final file = ModelFileSpec(
        url: 'https://sedasanj.ir/jalase-negar-models/v1/lab-v1/model.tzf.gz',
        filename: 'model.tzf',
        sizeBytes: compressed.length,
        sha256: sha256.convert(compressed).toString(),
        gzipPayload: (
          sizeBytes: scenario == 'oversize' ? bytes.length - 1 : bytes.length,
          sha256: sha256
              .convert(scenario == 'hash' ? [3, 2, 1] : bytes)
              .toString(),
        ),
      );
      final bundle = ModelSpec(
        id: spec.id,
        kind: spec.kind,
        nameFa: '',
        descriptionFa: '',
        repoUrl: '',
        files: [file],
        verifyDownload: true,
      );
      final downloader = ModelDownloader(
        store,
        adapter: _Adapter((_) => ResponseBody.fromBytes(compressed, 200)),
      );
      final states = <DownloadState>[];
      await downloader.download(bundle, onState: states.add);
      final target = File(store.filePath(bundle, file));
      expect(await File(store.partPath(bundle, file)).exists(), isFalse);
      if (scenario == 'valid') {
        expect(states.last.status, DownloadStatus.completed);
        expect(await target.readAsBytes(), bytes);
        expect(await store.isInstalled(bundle), isTrue);
        expect(await store.bytesOnDisk(bundle), compressed.length);
        await target.writeAsBytes([3, 2, 1]);
        expect(await store.isInstalled(bundle), isFalse);
      } else {
        expect(states.last.status, DownloadStatus.failed);
        expect(states.last.error, contains('JN-MDL-0002'));
        expect(await store.dirFor(bundle).list().toList(), isEmpty);
        expect(await store.isInstalled(bundle), isFalse);
      }
    });
  }
}
