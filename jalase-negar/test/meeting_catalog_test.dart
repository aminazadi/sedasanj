import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/db/app_database.dart';
import 'package:jalase_negar/features/catalog/data/catalog_repository.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';

const _origin = 'https://catalog.example';
const _cacheKey = 'catalog:$_origin:output-types';
const _path = '/v1/jalase-negar/catalog/output-types';

Map<String, dynamic> _catalog(String code) => {
  'items': [
    {'code': code, 'title': 'خروجی جلسه'},
  ],
};

void main() {
  setUpAll(sqfliteFfiInit);
  late AppDatabase db;
  setUp(() async {
    db = await AppDatabase.open(
      inMemoryDatabasePath,
      factory: databaseFactoryFfi,
    );
  });
  tearDown(() async => db.db.close());

  Future<void> cache(Object body, String etag) => db.setSetting(
    _cacheKey,
    jsonEncode({'etag': etag, 'body': body, 'at': 0}),
  );

  test(
    'refresh revalidates the old catalog and displays newly published types',
    () async {
      await cache(_catalog('old'), '"old"');
      final dio = Dio(BaseOptions(baseUrl: _origin));
      dio.interceptors.add(
        InterceptorsWrapper(
          onRequest: (request, handler) {
            expect(request.uri.toString(), '$_origin$_path');
            expect(request.headers['If-None-Match'], '"old"');
            expect(request.headers['Cache-Control'], 'no-cache');
            handler.resolve(
              Response(
                requestOptions: request,
                statusCode: 200,
                data: _catalog('published'),
                headers: Headers.fromMap({
                  'etag': ['"new"'],
                }),
              ),
            );
          },
        ),
      );
      final results = await CatalogRepository(
        db: db,
        serverUrl: _origin,
        dio: dio,
      ).outputTypes().toList();
      expect(results.map((result) => result.value.single.code), [
        'old',
        'published',
      ]);
      expect(results.map((result) => result.fromCache), [true, false]);
      expect(jsonDecode((await db.getSetting(_cacheKey))!)['etag'], '"new"');
    },
  );

  test('a 304 keeps the complete validated list from the cache', () async {
    await cache({
      'items': [
        {'code': 'minutes', 'title': 'صورت جلسه عمومی', 'automatic': true},
        {'code': 'published', 'title': 'خروجی جلسه'},
      ],
    }, '"stored"');
    final dio = Dio(BaseOptions(baseUrl: _origin));
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (request, handler) {
          expect(request.headers['If-None-Match'], '"stored"');
          handler.resolve(Response(requestOptions: request, statusCode: 304));
        },
      ),
    );
    final results = await CatalogRepository(
      db: db,
      serverUrl: _origin,
      dio: dio,
    ).outputTypes().toList();
    expect(results.single.value.map((type) => type.code), [
      'minutes',
      'published',
    ]);
  });

  test('an invalid cached body is never sent as an ETag validator', () async {
    await cache({'detail': 'Not Found'}, '"bad"');
    final dio = Dio(BaseOptions(baseUrl: _origin));
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (request, handler) {
          expect(request.headers, isNot(contains('If-None-Match')));
          handler.resolve(
            Response(
              requestOptions: request,
              statusCode: 200,
              data: _catalog('published'),
            ),
          );
        },
      ),
    );
    final results = await CatalogRepository(
      db: db,
      serverUrl: _origin,
      dio: dio,
    ).outputTypes().toList();
    expect(results.single.value.single.code, 'published');
  });

  test('invalid fresh data keeps the last valid cache', () async {
    await cache(_catalog('saved'), '"saved"');
    final dio = Dio(BaseOptions(baseUrl: _origin));
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (request, handler) {
          handler.resolve(
            Response(
              requestOptions: request,
              statusCode: 200,
              data: {'detail': 'Not Found'},
            ),
          );
        },
      ),
    );
    final results = await CatalogRepository(
      db: db,
      serverUrl: _origin,
      dio: dio,
    ).outputTypes().toList();
    expect(results.single.value.single.code, 'saved');
    expect(jsonDecode((await db.getSetting(_cacheKey))!)['etag'], '"saved"');
  });
}
