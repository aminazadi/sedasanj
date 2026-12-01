import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/distribution.dart';
import '../../../core/utils/format.dart';
import '../../plans/data/billing_models.dart';

/// Where «درخواست بازپرداخت» sends the buyer: support with the order number
/// already attached, so the person does not have to retype it.
Uri refundRequestUri(String orderNumber) => Uri.https(
  'sedasanj.ir',
  '/contact',
  {'topic': 'refund', 'order': orderNumber},
);

Color orderStatusColor(BuildContext context, String status) {
  final colors = SsColors.of(context);
  return switch (status) {
    'paid' => colors.success,
    'draft' || 'pending_payment' => colors.warning,
    'canceled' || 'refunded' => colors.neutral,
    'partially_refunded' => colors.warning,
    _ => colors.neutral,
  };
}

/// What a store build shows where the bank button would be. The wording names the store and
/// the next action, because an order opened before the update can still be payable here.
class StoreOnlyPayNote extends StatelessWidget {
  const StoreOnlyPayNote({super.key, this.withPlansButton = false});

  /// True where there is room for the button that actually completes a purchase.
  final bool withPlansButton;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'این سفارش با درگاه بانکی پرداخت نمی‌شود. در نسخهٔ $storeChannelName '
          'خرید و تمدید فقط از پنجرهٔ پرداخت خود فروشگاه انجام می‌شود؛ سفارش '
          'پرداخت‌نشده را رها کنید و از «پلن و مصرف» دوباره خرید کنید.',
          style: theme.textTheme.bodySmall,
        ),
        if (withPlansButton) ...[
          const SizedBox(height: 10),
          SizedBox(
            width: double.infinity,
            child: FilledButton.tonal(
              onPressed: () => context.push('/plans'),
              child: const Text('رفتن به پلن و مصرف'),
            ),
          ),
        ],
      ],
    );
  }
}

class OrderTile extends StatelessWidget {
  const OrderTile({
    super.key,
    required this.order,
    required this.onTap,
    this.onPay,
    this.paying = false,
    this.storeOnly,
  });

  final OrderSummary order;
  final VoidCallback onTap;
  final VoidCallback? onPay;
  final bool paying;

  /// Defaults to this build's channel; tests pass it explicitly.
  final bool? storeOnly;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final theme = Theme.of(context);
    final store = storeOnly ?? isStoreBuild;
    return SsCard(
      onTap: onTap,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(order.kindLabel, style: theme.textTheme.bodyMedium),
              ),
              SsBadge(
                order.statusLabel,
                color: orderStatusColor(context, order.status),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'شمارهٔ سفارش ${toPersianDigits(order.number)}',
                      style: theme.textTheme.bodySmall,
                      textDirection: TextDirection.rtl,
                    ),
                    if (order.createdAt != null) ...[
                      const SizedBox(height: 2),
                      Text(
                        formatJalaliDay(order.createdAt!.toLocal()),
                        style: theme.textTheme.bodySmall,
                      ),
                    ],
                  ],
                ),
              ),
              Text(
                formatToman(order.amountToman),
                style: theme.textTheme.bodyMedium?.copyWith(color: colors.ink),
              ),
            ],
          ),
          if (onPay != null) ...[
            const SizedBox(height: 10),
            SizedBox(
              width: double.infinity,
              child: FilledButton(
                onPressed: paying ? null : onPay,
                child: paying
                    ? const SsProcessingMark(size: 18)
                    : const Text('ادامهٔ پرداخت'),
              ),
            ),
          ] else if (store && order.payable) ...[
            // No button at all: a store build may not send anyone to a bank page.
            const SizedBox(height: 10),
            const StoreOnlyPayNote(),
          ],
        ],
      ),
    );
  }
}
