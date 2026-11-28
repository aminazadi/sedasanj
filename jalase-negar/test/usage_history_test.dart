import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/core/utils/format.dart';
import 'package:jalase_negar/features/account/application/account_providers.dart';
import 'package:jalase_negar/features/account/presentation/usage_history_screen.dart';
import 'package:jalase_negar/features/plans/data/billing_models.dart';

void main() {
  test('usage history keeps empty days and the reported total', () {
    final history = UsageHistory.fromJson({
      'days': 3,
      'tokens_per_hour': 40000,
      'total_tokens': 60000,
      'total_hours': 1.5,
      'items': [
        {'day': '2026-11-26', 'tokens': 20000, 'hours': 0.5},
        {'day': '2026-11-27', 'tokens': 0, 'hours': 0},
        {'day': '2026-11-28', 'tokens': 40000, 'hours': 1},
      ],
    });

    expect(history.items, hasLength(3));
    expect(history.peakTokens, 40000);
    expect(history.totalHours, 1.5);
    expect(history.items[1].tokens, 0);
  });

  test('counts use Persian digits and a thousands separator', () {
    expect(formatCount(60000), '۶۰٬۰۰۰');
    expect(formatCount(0), '۰');
    expect(formatCount(-1500), '−۱٬۵۰۰');
  });

  testWidgets('the screen shows the total and each day', (tester) async {
    final history = UsageHistory(
      days: 2,
      tokensPerHour: 40000,
      totalTokens: 60000,
      totalHours: 1.5,
      items: [
        UsageDay(day: '2026-11-27', tokens: 20000, hours: 0.5),
        UsageDay(day: '2026-11-28', tokens: 40000, hours: 1),
      ],
    );
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          usageHistoryProvider(30).overrideWith((ref) async => history),
        ],
        child: MaterialApp(
          theme: buildAppTheme(),
          locale: const Locale('fa'),
          supportedLocales: const [Locale('fa')],
          localizationsDelegates: GlobalMaterialLocalizations.delegates,
          home: const UsageHistoryScreen(),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('۱٫۵ ساعت'), findsOneWidget);
    expect(find.text('۶۰٬۰۰۰'), findsOneWidget);
    expect(find.text('۱ ساعت'), findsOneWidget);
    expect(find.text('۰٫۵ ساعت'), findsOneWidget);
    expect(find.textContaining('هر ساعت پردازش'), findsOneWidget);
  });
}
