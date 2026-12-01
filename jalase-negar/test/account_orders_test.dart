import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/features/account/data/order_widgets.dart';
import 'package:jalase_negar/features/account/presentation/payment_result_screen.dart';
import 'package:jalase_negar/features/plans/data/billing_models.dart';

void main() {
  test('a receipt carries its lines, tax, invoice and bank reference', () {
    final receipt = OrderReceipt.fromJson({
      'id': 'o1',
      'number': 'JN-1405-0007',
      'kind': 'subscription',
      'status': 'paid',
      'amount_toman': 308000,
      'tax_toman': 28000,
      'paid_at': '2026-11-28T09:30:00Z',
      'needs_attention': false,
      'items': [
        {
          'kind': 'subscription',
          'description': 'اشتراک جلسه‌نگار برنزی - ماهانه',
          'quantity': 1,
          'unit_price_toman': 280000,
          'total_toman': 280000,
        },
        {
          'kind': 'tax',
          'description': 'مالیات',
          'quantity': 1,
          'unit_price_toman': 28000,
          'total_toman': 28000,
        },
      ],
      'invoice': {
        'id': 'i1',
        'number': 'INV-JN-1405-0007',
        'amount_toman': 308000,
        'net_toman': 280000,
        'tax_toman': 28000,
        'tax_percent': 10,
        'issued_at': '2026-11-28T09:31:00Z',
      },
      'payment': {
        'gateway': 'zarinpal',
        'gateway_label': 'زرین‌پال',
        'status': 'verified',
        'ref_id': 'A12345',
        'card_pan': '6037-****-1234',
        'failure_code': null,
      },
    });

    expect(receipt.paid, isTrue);
    expect(receipt.lines, hasLength(2));
    expect(receipt.taxToman, 28000);
    expect(receipt.invoice?.taxPercent, 10);
    expect(receipt.payment?.refId, 'A12345');
    expect(receipt.payment?.gatewayLabel, 'زرین‌پال');
  });

  test('a canceled term is not usable and shows why', () {
    final subscription = SubscriptionInfo.fromJson({
      'status': 'canceled',
      'plan': {'code': 'jn_silver', 'name': 'جلسه‌نگار نقره‌ای'},
      'billing_period': 'monthly',
      'period_end': '2026-12-20T00:00:00Z',
      'days_left': 22,
      'cancel_at_period_end': true,
      'renew_price_toman': 480000,
      'can_renew': true,
      'monthly_hours': 40,
    });

    expect(subscription.usable, isFalse);
    expect(subscription.cancelAtPeriodEnd, isTrue);
    expect(subscription.statusLabel, 'لغوشده');
    expect(subscription.monthlyHours, 40);
  });

  testWidgets('an unpaid order offers to continue the payment', (tester) async {
    var paid = 0;
    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(),
        locale: const Locale('fa'),
        supportedLocales: const [Locale('fa')],
        localizationsDelegates: GlobalMaterialLocalizations.delegates,
        home: Scaffold(
          body: OrderTile(
            order: OrderSummary(
              id: 'o-late',
              number: '1405-19',
              kind: 'token_pack',
              status: 'pending_payment',
              amountToman: 66000,
              createdAt: DateTime(2026, 11, 27),
            ),
            onTap: () {},
            onPay: () => paid++,
          ),
        ),
      ),
    );

    expect(find.text('در انتظار پرداخت'), findsOneWidget);
    expect(find.text('۶۶٬۰۰۰ تومان'), findsOneWidget);
    expect(find.text('ساعت اضافه'), findsOneWidget);
    await tester.tap(find.text('ادامهٔ پرداخت'));
    expect(paid, 1);
  });

  testWidgets('a paid order has no pay button', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(),
        locale: const Locale('fa'),
        supportedLocales: const [Locale('fa')],
        localizationsDelegates: GlobalMaterialLocalizations.delegates,
        home: Scaffold(
          body: OrderTile(
            order: OrderSummary(
              id: 'o-paid',
              number: '1405-20',
              kind: 'subscription',
              status: 'paid',
              amountToman: 308000,
              paidAt: DateTime(2026, 11, 28),
            ),
            onTap: () {},
          ),
        ),
      ),
    );

    expect(find.text('پرداخت‌شده'), findsOneWidget);
    expect(find.text('ادامهٔ پرداخت'), findsNothing);
  });

  testWidgets('a store build offers no bank button and says where to pay', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(),
        locale: const Locale('fa'),
        supportedLocales: const [Locale('fa')],
        localizationsDelegates: GlobalMaterialLocalizations.delegates,
        home: Scaffold(
          body: OrderTile(
            order: OrderSummary(
              id: 'o-store',
              number: '1405-21',
              kind: 'token_pack',
              status: 'pending_payment',
              amountToman: 66000,
              createdAt: DateTime(2026, 11, 27),
            ),
            onTap: () {},
            onPay: null,
            storeOnly: true,
          ),
        ),
      ),
    );

    expect(find.text('ادامهٔ پرداخت'), findsNothing);
    expect(find.textContaining('فقط از پنجرهٔ پرداخت خود فروشگاه'), findsOneWidget);
  });

  test('a refund request carries the order number to support', () {
    final uri = refundRequestUri('1405-20');
    expect(uri.host, 'sedasanj.ir');
    expect(uri.path, '/contact');
    expect(uri.queryParameters['topic'], 'refund');
    expect(uri.queryParameters['order'], '1405-20');
  });

  test('the bank return status maps to the right result page', () {
    expect(paymentOutcomeFor('paid'), PaymentOutcome.paid);
    expect(paymentOutcomeFor(null, hint: 'paid'), PaymentOutcome.paid);
    expect(paymentOutcomeFor('pending_payment'), PaymentOutcome.pending);
    expect(paymentOutcomeFor(null, hint: 'pending'), PaymentOutcome.pending);
    expect(paymentOutcomeFor('canceled'), PaymentOutcome.failed);
    expect(paymentOutcomeFor('failed'), PaymentOutcome.failed);
    expect(paymentOutcomeFor('refunded'), PaymentOutcome.refunded);
    // A deep link that arrives before the server knows the answer stays neutral.
    expect(paymentOutcomeFor(null), PaymentOutcome.pending);
  });
}
