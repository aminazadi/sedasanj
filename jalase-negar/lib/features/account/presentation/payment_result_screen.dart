import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_toast.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/api_client.dart';
import '../../../core/platform/distribution.dart';
import '../../../core/utils/format.dart';
import '../../plans/data/billing_models.dart';
import '../../settings/application/connection_controller.dart';
import '../application/account_providers.dart';
import '../data/order_widgets.dart';

/// What the buyer sees after the bank sends them back through
/// `jalasenegar://payment/result?order=…`.
enum PaymentOutcome { paid, pending, failed, refunded, missing }

/// The order status decides the page; the deep-link hint only fills the gap
/// while the server is still catching up with the bank callback.
PaymentOutcome paymentOutcomeFor(String? status, {String? hint}) {
  final value = status ?? hint ?? '';
  return switch (value) {
    'paid' || 'partially_refunded' => PaymentOutcome.paid,
    'refunded' => PaymentOutcome.refunded,
    'canceled' ||
    'failed' ||
    'superseded' ||
    'expired' => PaymentOutcome.failed,
    'draft' || 'pending_payment' || 'pending' => PaymentOutcome.pending,
    _ => PaymentOutcome.pending,
  };
}

class PaymentResultScreen extends ConsumerStatefulWidget {
  const PaymentResultScreen({super.key, this.orderId, this.statusHint});

  final String? orderId;
  final String? statusHint;

  @override
  ConsumerState<PaymentResultScreen> createState() =>
      _PaymentResultScreenState();
}

class _PaymentResultScreenState extends ConsumerState<PaymentResultScreen>
    with WidgetsBindingObserver {
  static const _pollEvery = Duration(seconds: 3);
  static const _maxPolls = 20;

  Timer? _timer;
  var _polls = 0;
  var _checking = false;
  var _settled = false;
  var _paying = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    if (widget.orderId != null) _startPolling();
  }

  @override
  void dispose() {
    _timer?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed && widget.orderId != null) {
      _check();
    }
  }

  void _startPolling() {
    _timer?.cancel();
    _timer = Timer.periodic(_pollEvery, (_) {
      if (_settled || _polls >= _maxPolls) {
        _timer?.cancel();
        return;
      }
      _polls++;
      _check();
    });
  }

  Future<void> _check() async {
    final orderId = widget.orderId;
    if (orderId == null || _checking) return;
    setState(() => _checking = true);
    ref.invalidate(orderReceiptProvider(orderId));
    try {
      final receipt = await ref.read(orderReceiptProvider(orderId).future);
      if (!mounted) return;
      if (paymentOutcomeFor(receipt.status) != PaymentOutcome.pending) {
        _finish(receipt);
      }
    } on Object {
      // The page below keeps the manual retry; a network blip is not a verdict.
    } finally {
      if (mounted) setState(() => _checking = false);
    }
  }

  void _finish(OrderReceipt receipt) {
    if (_settled) return;
    _settled = true;
    _timer?.cancel();
    ref.invalidate(usageProvider);
    ref.invalidate(personalProfileProvider);
    ref.invalidate(subscriptionProvider);
    if (receipt.paid) {
      SsToastHost.show(
        context,
        'پرداخت تأیید شد؛ ساعت‌ها به حساب شما اضافه شد.',
      );
    }
  }

  Future<void> _payAgain(OrderReceipt receipt) async {
    if (_paying) return;
    setState(() => _paying = true);
    try {
      final client = await ref.read(personalClientProvider.future);
      final url = await client.payOrderWithAvailableGateway(
        receipt.id,
        receipt.amountToman,
      );
      final opened = await launchUrl(
        Uri.parse(url),
        mode: LaunchMode.externalApplication,
      );
      if (!opened && mounted) {
        await SsToastHost.show(
          context,
          'باز کردن صفحهٔ بانک ممکن نشد؛ دوباره تلاش کنید.',
        );
      }
    } on Object catch (error) {
      if (mounted) await SsToastHost.show(context, error.toString());
    } finally {
      if (mounted) setState(() => _paying = false);
    }
  }

  void _leave() {
    if (context.canPop()) {
      context.pop();
    } else {
      context.go('/account');
    }
  }

  @override
  Widget build(BuildContext context) {
    final orderId = widget.orderId;
    return Scaffold(
      appBar: SsAppBar(
        title: const Text('نتیجهٔ پرداخت'),
        leading: IconButton(
          icon: const Icon(Icons.close),
          tooltip: 'بستن',
          onPressed: _leave,
        ),
      ),
      body: orderId == null
          ? _MissingOrder(onLeave: _leave)
          : ref
                .watch(orderReceiptProvider(orderId))
                .when(
                  loading: () =>
                      const Center(child: SsProcessingMark(size: 30)),
                  error: (error, _) => _LoadError(
                    message: _resultError(error),
                    onRetry: _check,
                    onLeave: _leave,
                  ),
                  data: (receipt) => _Body(
                    receipt: receipt,
                    outcome: paymentOutcomeFor(
                      receipt.status,
                      hint: widget.statusHint,
                    ),
                    checking: _checking,
                    paying: _paying,
                    onCheck: _check,
                    // A store build has no bank page to return to; the panel says where
                    // payment happens instead of offering a retry that cannot work.
                    onPay: isStoreBuild ? null : () => _payAgain(receipt),
                    storeOnly: isStoreBuild,
                    onReceipt: () =>
                        context.push('/account/orders/${receipt.id}'),
                    onLeave: _leave,
                    onPlans: () => context.go('/plans'),
                  ),
                ),
    );
  }
}

class _Body extends StatelessWidget {
  const _Body({
    required this.receipt,
    required this.outcome,
    required this.checking,
    required this.paying,
    required this.onCheck,
    required this.onPay,
    required this.onReceipt,
    required this.onLeave,
    required this.onPlans,
    this.storeOnly = false,
  });

  final OrderReceipt receipt;
  final PaymentOutcome outcome;
  final bool checking;
  final bool paying;
  final VoidCallback onCheck;

  /// Null in a store build: there is no bank page to pay again on.
  final VoidCallback? onPay;
  final VoidCallback onReceipt;
  final VoidCallback onLeave;
  final VoidCallback onPlans;
  final bool storeOnly;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final theme = Theme.of(context);
    final (icon, tint, title, message) = switch (outcome) {
      PaymentOutcome.paid => (
        Icons.check_circle_outline,
        colors.success,
        'پرداخت تأیید شد',
        'ساعت‌های خریداری‌شده به حساب شما اضافه شد.',
      ),
      PaymentOutcome.refunded => (
        Icons.undo,
        colors.neutral,
        'این سفارش بازپرداخت شده است',
        'مبلغ به حساب شما برگشته است. اگر این بازپرداخت را انتظار نداشتید، '
            'با پشتیبانی تماس بگیرید.',
      ),
      PaymentOutcome.failed => (
        Icons.error_outline,
        colors.danger,
        'پرداخت انجام نشد',
        'مبلغی از حساب شما کم نشده است. می‌توانید دوباره تلاش کنید.',
      ),
      PaymentOutcome.pending => (
        Icons.hourglass_top,
        colors.warning,
        'در حال تأیید پرداخت',
        'بانک هنوز نتیجه را به ما نداده است. این صفحه خودش بررسی می‌کند؛ '
            'لطفاً دوباره پرداخت نکنید.',
      ),
      PaymentOutcome.missing => (
        Icons.search_off,
        colors.neutral,
        'سفارش پیدا نشد',
        'لینک بازگشت ناقص است. سفارش‌های خود را ببینید.',
      ),
    };

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        SsCard(
          child: Column(
            children: [
              Icon(icon, size: 56, color: tint),
              const SizedBox(height: 12),
              Text(title, style: theme.textTheme.titleLarge),
              const SizedBox(height: 6),
              Text(
                message,
                textAlign: TextAlign.center,
                style: theme.textTheme.bodyMedium,
              ),
              const SizedBox(height: 16),
              Text(
                formatToman(receipt.amountToman),
                style: theme.textTheme.headlineSmall,
              ),
              const SizedBox(height: 4),
              Text(
                '${receipt.kindLabel} • شمارهٔ سفارش '
                '${toPersianDigits(receipt.number)}',
                textAlign: TextAlign.center,
                style: theme.textTheme.bodySmall,
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        if (outcome == PaymentOutcome.pending)
          SsCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'اگر مبلغ از حساب شما کسر شده، پرداخت شما ثبت شده است و '
                  'نیازی به پرداخت دوباره نیست. تأیید ممکن است چند دقیقه '
                  'طول بکشد.',
                  style: theme.textTheme.bodySmall,
                ),
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  onPressed: checking ? null : onCheck,
                  icon: checking
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: SsProcessingMark(size: 16),
                        )
                      : const Icon(Icons.refresh),
                  label: const Text('بررسی دوباره'),
                ),
              ],
            ),
          ),
        if (storeOnly && receipt.payable && outcome != PaymentOutcome.pending)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: SsCard(child: StoreOnlyPayNote(withPlansButton: true)),
          ),
        if (!storeOnly && receipt.payable && outcome != PaymentOutcome.pending)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: FilledButton(
              onPressed: paying ? null : onPay,
              child: paying
                  ? const SsProcessingMark(size: 18)
                  : const Text('پرداخت دوباره'),
            ),
          ),
        if (outcome == PaymentOutcome.paid ||
            outcome == PaymentOutcome.refunded)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: FilledButton.tonal(
              onPressed: onReceipt,
              child: const Text('مشاهدهٔ رسید'),
            ),
          ),
        if (outcome == PaymentOutcome.failed ||
            outcome == PaymentOutcome.missing)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: FilledButton.tonal(
              onPressed: onPlans,
              child: const Text('دیدن پلن‌ها'),
            ),
          ),
        TextButton(
          onPressed: onLeave,
          child: Text(
            outcome == PaymentOutcome.paid ? 'بازگشت به حساب' : 'بستن',
          ),
        ),
      ],
    );
  }
}

class _MissingOrder extends StatelessWidget {
  const _MissingOrder({required this.onLeave});

  final VoidCallback onLeave;

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        SsCard(
          child: Column(
            children: [
              const Icon(Icons.search_off, size: 48),
              const SizedBox(height: 12),
              const Text(
                'سفارش این لینک پیدا نشد. از فهرست سفارش‌ها نتیجه را ببینید.',
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: 12),
              FilledButton(
                onPressed: () => context.go('/account/orders'),
                child: const Text('سفارش‌های من'),
              ),
              TextButton(onPressed: onLeave, child: const Text('بستن')),
            ],
          ),
        ),
      ],
    );
  }
}

class _LoadError extends StatelessWidget {
  const _LoadError({
    required this.message,
    required this.onRetry,
    required this.onLeave,
  });

  final String message;
  final VoidCallback onRetry;
  final VoidCallback onLeave;

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        SsCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(message),
              const SizedBox(height: 10),
              OutlinedButton(
                onPressed: onRetry,
                child: const Text('تلاش دوباره'),
              ),
              TextButton(onPressed: onLeave, child: const Text('بستن')),
            ],
          ),
        ),
      ],
    );
  }
}

String _resultError(Object error) {
  if (error is ApiException) return error.message;
  return 'دریافت نتیجهٔ پرداخت ممکن نشد؛ اتصال را بررسی کنید.';
}
