import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/features/account/application/account_providers.dart';
import 'package:jalase_negar/features/account/presentation/credit_ledger_screen.dart';
import 'package:jalase_negar/features/plans/data/billing_models.dart';

void main() {
  testWidgets('the ledger separates purchases from spending', (tester) async {
    tester.view.physicalSize = const Size(400, 900);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          creditLedgerProvider.overrideWithValue(
            AsyncValue.data(
              CreditLedgerPage(
                total: 2,
                balanceTokens: 400,
                items: [
                  CreditLedgerEntry(
                    id: 'l2',
                    deltaTokens: -600,
                    balanceAfter: 400,
                    source: 'usage',
                    description: 'مصرف پردازش هوش مصنوعی',
                    createdAt: DateTime(2026, 11, 29, 10),
                  ),
                  CreditLedgerEntry(
                    id: 'l1',
                    deltaTokens: 1000,
                    balanceAfter: 1000,
                    source: 'purchase',
                    description: 'خرید ۱٬۰۰۰ توکن',
                    createdAt: DateTime(2026, 11, 28, 9),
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
          home: const CreditLedgerScreen(),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('۴۰۰ توکن'), findsOneWidget);
    expect(find.text('خرید ساعت اضافه'), findsOneWidget);
    expect(find.text('مصرف'), findsOneWidget);
    expect(find.text('+۱٬۰۰۰'), findsOneWidget);
    expect(find.text('−۶۰۰'), findsOneWidget);
    expect(find.text('مانده ۴۰۰'), findsOneWidget);
  });
}
