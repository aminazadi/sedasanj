import 'package:flutter/material.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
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

class OrderTile extends StatelessWidget {
  const OrderTile({
    super.key,
    required this.order,
    required this.onTap,
    this.onPay,
    this.paying = false,
  });

  final OrderSummary order;
  final VoidCallback onTap;
  final VoidCallback? onPay;
  final bool paying;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final theme = Theme.of(context);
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
                    ? const SsDots.onPrimary(fadeToEnd: true)
                    : const Text('ادامهٔ پرداخت'),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
