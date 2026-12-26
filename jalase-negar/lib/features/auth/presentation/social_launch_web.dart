import 'package:web/web.dart' as web;

Future<bool> launchSocial(Uri target, String token) async {
  final popup = web.window.open('about:blank', '_blank');
  if (popup == null) return false;
  popup.opener = null;
  final form = web.HTMLFormElement()
    ..method = 'post'
    ..action = target.toString();
  form.appendChild(
    web.HTMLInputElement()
      ..type = 'hidden'
      ..name = 'launch_token'
      ..value = token,
  );
  popup.document.body!.appendChild(form);
  form.submit();
  return true;
}
