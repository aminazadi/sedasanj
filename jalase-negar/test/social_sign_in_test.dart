import 'package:flutter/material.dart';
import 'package:jalase_negar/core/platform/api_client.dart';
import 'package:jalase_negar/features/auth/presentation/social_sign_in.dart';
import 'package:flutter_test/flutter_test.dart';

class _Api extends ApiClient {
  _Api(this.totp) : super(serverUrl: 'https://api.example');
  final bool totp;

  @override
  Future<Map<String, dynamic>> social(
    String action, [
    Map<String, dynamic>? data,
  ]) async {
    switch (action) {
      case 'providers/jalase':
        return {
          'providers': ['google'],
        };
      case 'start':
        expect(data?['automatic'], isTrue);
        return {
          'flow_id': 'id',
          'proof': 'proof',
          'url': 'https://api.example/launch',
          'launch_token': 'ticket',
        };
      case 'status':
        expect(data, {'flow_id': 'id', 'proof': 'proof'});
        return {'verified': true, 'linked': true, 'requires_totp': totp};
      default:
        throw StateError(action);
    }
  }
}

void main() {
  for (final totp in [false, true]) {
    testWidgets('browser return respects second factor (totp=$totp)', (
      tester,
    ) async {
      var launches = 0;
      Map<String, dynamic>? confirmed;
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SocialSignIn(
              client: _Api(totp),
              launcher: (url, token) async {
                expect(token, 'ticket');
                launches++;
                return true;
              },
              onConfirm: (proof) async {
                confirmed = proof;
                return true;
              },
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('ادامه با گوگل'));
      await tester.pumpAndSettle();
      expect(launches, 1);
      expect(find.text('ticket'), findsNothing);
      expect(find.text('کپی کد ورود'), findsNothing);
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
      await tester.pump();
      tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await tester.pumpAndSettle();
      expect(
        confirmed,
        totp ? null : {'flow_id': 'id', 'proof': 'proof'},
        reason: tester
            .widgetList<Text>(find.byType(Text))
            .map((t) => t.data)
            .join(' '),
      );
      if (totp) expect(find.text('کد دومرحله‌ای'), findsOneWidget);
    });
  }
}
