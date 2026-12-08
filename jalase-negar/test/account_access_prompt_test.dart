import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:jalase_negar/features/meetings/presentation/send_meeting_action.dart';

void main() {
  for (final choice in ['personal', 'org']) {
    testWidgets('account prompt opens the $choice connection route', (
      tester,
    ) async {
      final router = GoRouter(
        initialLocation: '/?tab=output',
        routes: [
          GoRoute(
            path: '/',
            builder: (context, state) => Scaffold(
              body: TextButton(
                onPressed: () => showAccountAccessChoices(context),
                child: const Text('open'),
              ),
            ),
          ),
          GoRoute(
            path: '/login',
            builder: (context, state) =>
                Text('login:${state.uri.queryParameters['return']}'),
          ),
          GoRoute(
            path: '/settings',
            builder: (context, state) =>
                Text('settings:${state.uri.queryParameters['tab']}'),
          ),
        ],
      );
      addTearDown(router.dispose);
      await tester.pumpWidget(MaterialApp.router(routerConfig: router));
      await tester.tap(find.text('open'));
      await tester.pumpAndSettle();
      expect(find.text('ورود به حساب شخصی'), findsOneWidget);
      expect(find.text('اتصال به سازمان'), findsOneWidget);
      await tester.tap(
        find.text(
          choice == 'personal' ? 'ورود به حساب شخصی' : 'اتصال به سازمان',
        ),
      );
      await tester.pumpAndSettle();
      expect(
        find.text(choice == 'personal' ? 'login:/?tab=output' : 'settings:org'),
        findsOneWidget,
      );
    });
  }
}
