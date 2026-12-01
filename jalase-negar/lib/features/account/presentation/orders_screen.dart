import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../app/widgets/ss_toast.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/api_client.dart';
import '../../../core/platform/distribution.dart';
import '../../../core/utils/format.dart';
import '../../plans/data/billing_models.dart';
import '../../settings/application/connection_controller.dart';
import '../data/order_widgets.dart';

/// Every purchase of the personal account, newest first, with the receipts a
/// person needs for an expense report.
class OrdersScreen extends ConsumerStatefulWidget {
  const OrdersScreen({super.key});

  @override
  ConsumerState<OrdersScreen> createState() => _OrdersScreenState();
}

class _OrdersScreenState extends ConsumerState<OrdersScreen>
    with WidgetsBindingObserver {
  static const _pageSize = 20;
  final _items = <OrderSummary>[];
  var _offset = 0;
  var _total = 0;
  var _loading = true;
  var _loadingMore = false;
  String? _error;
  String? _payingId;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _load();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    // Coming back from the bank page is the usual way an order becomes paid.
    if (state == AppLifecycleState.resumed && !_loading) _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final client = await ref.read(personalClientProvider.future);
      final page = await client.orders(offset: 0, limit: _pageSize);
      if (!mounted) return;
      setState(() {
        _items
          ..clear()
          ..addAll(page.items);
        _total = page.total;
        _offset = page.items.length;
        _loading = false;
      });
    } on Object catch (error) {
      if (!mounted) return;
      setState(() {
        _error = _orderError(error);
        _loading = false;
      });
    }
  }

  Future<void> _loadMore() async {
    if (_loadingMore || _offset >= _total) return;
    setState(() => _loadingMore = true);
    try {
      final client = await ref.read(personalClientProvider.future);
      final page = await client.orders(offset: _offset, limit: _pageSize);
      if (!mounted) return;
      setState(() {
        _items.addAll(page.items);
        _offset += page.items.length;
        _total = page.total;
      });
    } on Object catch (error) {
      if (mounted) await SsToastHost.show(context, _orderError(error));
    } finally {
      if (mounted) setState(() => _loadingMore = false);
    }
  }

  Future<void> _pay(OrderSummary order) async {
    if (_payingId != null) return;
    setState(() => _payingId = order.id);
    try {
      final client = await ref.read(personalClientProvider.future);
      final url = await client.payOrderWithAvailableGateway(
        order.id,
        order.amountToman,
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
      if (mounted) await SsToastHost.show(context, _orderError(error));
    } finally {
      if (mounted) setState(() => _payingId = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: SsAppBar(title: const Text('سفارش‌ها و رسیدها')),
      body: RefreshIndicator(
        onRefresh: _load,
        child: _loading
            ? const Center(child: SsDots())
            : _error != null
            ? ListView(
                physics: const AlwaysScrollableScrollPhysics(),
                padding: const EdgeInsets.all(16),
                children: [
                  SsCard(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(_error!),
                        const SizedBox(height: 10),
                        OutlinedButton(
                          onPressed: _load,
                          child: const Text('تلاش دوباره'),
                        ),
                      ],
                    ),
                  ),
                ],
              )
            : _items.isEmpty
            ? ListView(
                physics: const AlwaysScrollableScrollPhysics(),
                children: [
                  SizedBox(height: MediaQuery.sizeOf(context).height * 0.18),
                  SsEmptyState(
                    title: 'هنوز خریدی ثبت نشده',
                    hint: 'با خرید پلن یا ساعت اضافه، رسیدها همین‌جا می‌مانند.',
                    action: FilledButton(
                      onPressed: () => context.push('/plans'),
                      child: const Text('دیدن پلن‌ها'),
                    ),
                  ),
                ],
              )
            : ListView.builder(
                physics: const AlwaysScrollableScrollPhysics(),
                padding: const EdgeInsets.all(16),
                itemCount: _items.length + 1,
                itemBuilder: (context, index) {
                  if (index == _items.length) {
                    if (_offset >= _total) {
                      return Padding(
                        padding: const EdgeInsets.only(top: 8),
                        child: Text(
                          'همهٔ ${toPersianDigits('$_total')} سفارش نمایش داده شد.',
                          textAlign: TextAlign.center,
                          style: Theme.of(context).textTheme.bodySmall,
                        ),
                      );
                    }
                    return Padding(
                      padding: const EdgeInsets.only(top: 8),
                      child: OutlinedButton(
                        onPressed: _loadingMore ? null : _loadMore,
                        child: _loadingMore
                            ? const SsDots()
                            : const Text('نمایش سفارش‌های بیشتر'),
                      ),
                    );
                  }
                  final order = _items[index];
                  return Padding(
                    padding: const EdgeInsets.only(bottom: 8),
                    child: OrderTile(
                      order: order,
                      paying: _payingId == order.id,
                      onTap: () => context.push('/account/orders/${order.id}'),
                      // A store build has no bank page: it says so and sends the person back
                      // to «پلن و مصرف», where the store's own sheet sells the same product.
                      onPay: order.payable && !isStoreBuild
                          ? () => _pay(order)
                          : null,
                    ),
                  );
                },
              ),
      ),
    );
  }
}

String _orderError(Object error) => switch (error) {
  ApiException(:final message) => message,
  _ => 'دریافت سفارش‌ها ممکن نشد؛ اینترنت را بررسی کنید و دوباره تلاش کنید.',
};
