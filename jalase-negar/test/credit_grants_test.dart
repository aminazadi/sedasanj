import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/features/account/application/account_providers.dart';
import 'package:jalase_negar/features/account/presentation/credit_grants_screen.dart';
import 'package:jalase_negar/features/plans/data/billing_models.dart';

void main() {
  testWidgets('open grants show what is left and when they expire', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(400, 900);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          creditGrantsProvider.overrideWithValue(
            AsyncValue.data(
              CreditGrants(
                totalRemainingTokens: 600,
                items: [
                  CreditGrantInfo(
                    id: 'g1',
                    source: 'purchase',
                    totalTokens: 1000,
                    remainingTokens: 600,
                    createdAt: DateTime(2026, 11, 20),
                  ),
                  CreditGrantInfo(
                    id: 'g2',
                    source: 'reward',
                    totalTokens: 500,
                    remainingTokens: 100,
                    expiresAt: DateTime.now().add(const Duration(days: 3)),
                  ),
                ],
              ),
            ),
          ),
        ],
        child: MaterialApp(
          theme: buildAppTheme(),
          builder: (context, child) =>
              Directionality(textDirection: TextDirection.rtl, child: child!),
          home: const CreditGrantsScreen(),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('خرید ساعت اضافه'), findsOneWidget);
    expect(find.text('هدیهٔ نشان'), findsOneWidget);
    expect(find.text('۶۰۰ از ۱٬۰۰۰ توکن'), findsOneWidget);
    expect(find.text('بدون انقضا'), findsOneWidget);
    expect(find.textContaining('انقضا تا'), findsOneWidget);
  });
}
