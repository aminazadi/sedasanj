import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/features/account/application/account_providers.dart';
import 'package:jalase_negar/features/account/presentation/devices_screen.dart';
import 'package:jalase_negar/features/plans/data/billing_models.dart';

void main() {
  testWidgets('the phone in hand is marked and cannot sign itself out', (
    tester,
  ) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          sessionsProvider.overrideWith(
            (ref) async => [
              DeviceSession(
                id: 'current',
                label: 'این گوشی',
                prefix: 'jn_a',
                createdAt: DateTime(2026, 11, 1),
                lastUsedAt: DateTime(2026, 11, 28),
                current: true,
              ),
              DeviceSession(
                id: 'old',
                label: 'گوشی قدیمی',
                prefix: 'jn_b',
                createdAt: DateTime(2026, 10, 1),
                lastUsedAt: DateTime(2026, 11, 20),
                current: false,
              ),
            ],
          ),
        ],
        child: const MaterialApp(home: DevicesScreen()),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('این گوشی'), findsOneWidget);
    expect(find.text('این دستگاه'), findsOneWidget);
    expect(find.text('گوشی قدیمی'), findsOneWidget);
    // One row only: the current phone has no sign-out action.
    expect(find.widgetWithText(TextButton, 'خروج'), findsOneWidget);
  });
}
