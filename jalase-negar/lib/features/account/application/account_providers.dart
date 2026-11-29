import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../plans/data/billing_models.dart';
import '../../settings/application/connection_controller.dart';

/// The current term of the signed-in personal account. Nothing renews by
/// itself, so this is also where the next manual renewal price comes from.
final subscriptionProvider = FutureProvider.autoDispose<SubscriptionInfo>((
  ref,
) async {
  final client = await ref.watch(personalClientProvider.future);
  return client.subscription().timeout(
    const Duration(seconds: 20),
    onTimeout: () => throw StateError('subscription_timeout'),
  );
});

/// Purchases, newest first. Keyed by offset so "more" pages can cache.
final ordersProvider = FutureProvider.autoDispose.family<OrdersPage, int>((
  ref,
  offset,
) async {
  final client = await ref.watch(personalClientProvider.future);
  return client
      .orders(offset: offset)
      .timeout(
        const Duration(seconds: 20),
        onTimeout: () => throw StateError('orders_timeout'),
      );
});

final orderReceiptProvider = FutureProvider.autoDispose
    .family<OrderReceipt, String>((ref, orderId) async {
      final client = await ref.watch(personalClientProvider.future);
      return client
          .orderReceipt(orderId)
          .timeout(
            const Duration(seconds: 20),
            onTimeout: () => throw StateError('order_timeout'),
          );
    });

/// Open token grants with their expiry, so a disappearing balance has a reason.
final creditGrantsProvider = FutureProvider.autoDispose<CreditGrants>((
  ref,
) async {
  final client = await ref.watch(personalClientProvider.future);
  return client.creditGrants().timeout(
    const Duration(seconds: 20),
    onTimeout: () => throw StateError('credit_grants_timeout'),
  );
});
final creditLedgerProvider = FutureProvider.autoDispose<CreditLedgerPage>((
  ref,
) async {
  final client = await ref.watch(personalClientProvider.future);
  return client.creditLedger().timeout(
    const Duration(seconds: 20),
    onTimeout: () => throw StateError('credit_ledger_timeout'),
  );
});

final usageHistoryProvider = FutureProvider.autoDispose
    .family<UsageHistory, int>((ref, days) async {
      final client = await ref.watch(personalClientProvider.future);
      return client
          .usageHistory(days: days)
          .timeout(
            const Duration(seconds: 20),
            onTimeout: () => throw StateError('usage_history_timeout'),
          );
    });

/// Phones currently signed in to this account.
final sessionsProvider = FutureProvider.autoDispose<List<DeviceSession>>((
  ref,
) async {
  final client = await ref.watch(personalClientProvider.future);
  return client.sessions().timeout(
    const Duration(seconds: 20),
    onTimeout: () => throw StateError('sessions_timeout'),
  );
});
