import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/features/auth/presentation/social_launch_io.dart';

void main() {
  test('external browser receives a private one-use POST form', () async {
    final target = Uri.parse('https://api.example/v1/social-auth/launch/state');
    final client = HttpClient();
    addTearDown(() => client.close(force: true));
    Future<HttpClientResponse> get(Uri uri) async =>
        (await client.getUrl(uri)).close();
    final result = await launchSocial(
      target,
      'test-credential',
      open: (uri) async {
        expect(uri.host, '127.0.0.1');
        expect(uri.toString(), isNot(contains('test-credential')));
        final bad = await get(uri.replace(path: '/wrong'));
        expect(bad.statusCode, 404);
        await bad.drain<void>();
        final response = await get(uri);
        expect(response.headers.value('cache-control'), 'no-store');
        final body = await utf8.decoder.bind(response).join();
        expect(body, contains('method="post"'));
        expect(body, contains('name="launch_token" value="test-credential"'));
        expect(body, contains('document.forms[0].submit()'));
        expect(body, isNot(contains('browser_code')));
        try {
          final replay = await get(uri);
          expect(replay.statusCode, 404);
        } on IOException {
          // Closing the one-shot listener also rejects a replay.
        }
        return true;
      },
    );
    expect(result, isTrue);
  });
}
