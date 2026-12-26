import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:url_launcher/url_launcher.dart';

String _random() {
  final random = Random.secure();
  return base64Url
      .encode(List.generate(32, (_) => random.nextInt(256)))
      .replaceAll('=', '');
}

// External browsers only accept a URL. Serve a single POST form on loopback,
// keeping both the launch credential and the app proof out of browser history.
Future<bool> launchSocial(
  Uri target,
  String token, {
  Future<bool> Function(Uri)? open,
}) async {
  final server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
  final url = Uri.parse('http://127.0.0.1:${server.port}/${_random()}');
  final timeout = Timer(
    const Duration(seconds: 45),
    () => server.close(force: true),
  );
  var consumed = false;
  server.listen((request) async {
    final response = request.response;
    if (consumed || request.method != 'GET' || request.requestedUri != url) {
      response.statusCode = HttpStatus.notFound;
      await response.close();
      return;
    }
    consumed = true;
    final nonce = _random();
    const escape = HtmlEscape();
    response.headers
      ..contentType = ContentType.html
      ..set('Cache-Control', 'no-store')
      ..set('Referrer-Policy', 'origin')
      ..set(
        'Content-Security-Policy',
        "default-src 'none'; base-uri 'none'; frame-ancestors 'none'; script-src 'nonce-$nonce'",
      );
    response.write(
      '<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8">'
      '<form method="post" action="${escape.convert(target.toString())}">'
      '<input type="hidden" name="launch_token" value="${escape.convert(token)}"></form>'
      '<script nonce="$nonce">document.forms[0].submit()</script></html>',
    );
    try {
      await response.close();
    } finally {
      timeout.cancel();
      await server.close(force: true);
    }
  });
  var opened = false;
  try {
    opened =
        await (open?.call(url) ??
            launchUrl(url, mode: LaunchMode.externalApplication));
    return opened;
  } finally {
    if (!opened) {
      timeout.cancel();
      await server.close(force: true);
    }
  }
}
