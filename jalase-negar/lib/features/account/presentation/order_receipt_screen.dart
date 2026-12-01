import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:path_provider/path_provider.dart';
import 'package:share_plus/share_plus.dart';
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

/// One order as a receipt: what was bought, the tax, the invoice number and
/// the bank reference. A payable order can be paid from here too.
class OrderReceiptScreen extends ConsumerStatefulWidget {
  const OrderReceiptScreen({super.key, required this.orderId});

  final String orderId;

  @override
  ConsumerState<OrderReceiptScreen> createState() => _OrderReceiptScreenState();
}

class _OrderReceiptScreenState extends ConsumerState<OrderReceiptScreen>
    with WidgetsBindingObserver {
  var _paying = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      ref.invalidate(orderReceiptProvider(widget.orderId));
    }
  }

  Future<void> _pay(OrderReceipt receipt) async {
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
      if (mounted) await SsToastHost.show(context, _receiptError(error));
    } finally {
      if (mounted) setState(() => _paying = false);
    }
  }

  Future<void> _requestRefund(OrderReceipt receipt) async {
    await Clipboard.setData(ClipboardData(text: receipt.number));
    final uri = refundRequestUri(receipt.number);
    final opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (!mounted) return;
    await SsToastHost.show(
      context,
      opened
          ? 'شمارهٔ سفارش کپی شد؛ در صفحهٔ پشتیبانی، دستهٔ بازپرداخت را انتخاب کنید.'
          : 'شمارهٔ سفارش کپی شد؛ صفحهٔ پشتیبانی باز نشد.',
    );
  }

  @override
  Widget build(BuildContext context) {
    final receipt = ref.watch(orderReceiptProvider(widget.orderId));
    return Scaffold(
      appBar: SsAppBar(title: const Text('رسید سفارش')),
      body: receipt.when(
        loading: () => const Center(child: SsProcessingMark(size: 30)),
        error: (error, _) => ListView(
          padding: const EdgeInsets.all(16),
          children: [
            SsCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(_receiptError(error)),
                  const SizedBox(height: 10),
                  OutlinedButton(
                    onPressed: () =>
                        ref.invalidate(orderReceiptProvider(widget.orderId)),
                    child: const Text('تلاش دوباره'),
                  ),
                ],
              ),
            ),
          ],
        ),
        data: (order) => RefreshIndicator(
          onRefresh: () async {
            ref.invalidate(orderReceiptProvider(widget.orderId));
            await ref.read(orderReceiptProvider(widget.orderId).future);
          },
          child: ListView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.all(16),
            children: [
              _Header(order: order),
              const SizedBox(height: 12),
              _LinesCard(order: order),
              if (order.payment != null) ...[
                const SizedBox(height: 12),
                _PaymentCard(payment: order.payment!),
              ],
              if (order.invoice != null) ...[
                const SizedBox(height: 12),
                _InvoiceCard(invoice: order.invoice!),
              ],
              if (order.needsAttention) ...[
                const SizedBox(height: 12),
                SsCard(
                  color: SsColors.of(context).warning.withValues(alpha: 0.08),
                  child: Text(
                    'این پرداخت به بررسی نیاز دارد. اگر مبلغ از حساب شما کسر '
                    'شده، دوباره پرداخت نکنید و شمارهٔ سفارش '
                    '${toPersianDigits(order.number)} را به پشتیبانی بدهید.',
                  ),
                ),
              ],
              if (order.paid) ...[
                const SizedBox(height: 12),
                SsCard(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'بازپرداخت',
                        style: Theme.of(context).textTheme.titleMedium,
                      ),
                      const SizedBox(height: 6),
                      Text(
                        isStoreBuild
                            ? 'خریدهای $storeChannelName از پنل همان فروشگاه '
                                  'بازپرداخت می‌شوند. برای ثبت درخواست، شمارهٔ '
                                  'سفارش را کپی می‌کنیم و صفحهٔ پشتیبانی را باز '
                                  'می‌کنیم تا راهنمایی لازم را بدهد.'
                            : 'بازپرداخت به سیاست بازگشت وجه و میزان مصرف '
                                  'بستگی دارد. برای ثبت درخواست، شمارهٔ سفارش را '
                                  'کپی می‌کنیم و صفحهٔ پشتیبانی را باز می‌کنیم.',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                      const SizedBox(height: 10),
                      OutlinedButton.icon(
                        onPressed: () => _requestRefund(order),
                        icon: const Icon(Icons.support_agent_outlined),
                        label: Text(
                          isStoreBuild
                              ? 'پیگیری بازپرداخت از پشتیبانی'
                              : 'درخواست بازپرداخت',
                        ),
                      ),
                    ],
                  ),
                ),
              ],
              if (order.payable) ...[
                const SizedBox(height: 12),
                if (isStoreBuild)
                  const SsCard(child: StoreOnlyPayNote(withPlansButton: true))
                else
                  FilledButton(
                    onPressed: _paying ? null : () => _pay(order),
                    child: _paying
                        ? const SsProcessingMark(size: 18)
                        : const Text('پرداخت این سفارش'),
                  ),
              ],
              const SizedBox(height: 12),
              Text(
                'برای پیگیری مالی، شمارهٔ سفارش را نگه دارید. رسید بانکی '
                'پس از تأیید پرداخت همین‌جا کامل می‌شود.',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _Header extends StatelessWidget {
  const _Header({required this.order});

  final OrderReceipt order;

  @override
  Widget build(BuildContext context) {
    final colors = SsColors.of(context);
    final theme = Theme.of(context);
    final paid = order.paid;
    return SsCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  order.kindLabel,
                  style: theme.textTheme.titleMedium,
                ),
              ),
              SsBadge(
                order.statusLabel,
                color: orderStatusColor(context, order.status),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            'شمارهٔ سفارش ${toPersianDigits(order.number)}',
            style: theme.textTheme.bodySmall,
          ),
          if (order.paidAt != null)
            Text(
              'پرداخت در ${formatJalaliDate(order.paidAt!.toLocal())}',
              style: theme.textTheme.bodySmall,
            ),
          const SizedBox(height: 14),
          Text(
            formatToman(order.amountToman),
            style: theme.textTheme.headlineSmall?.copyWith(
              color: paid ? colors.primaryDark : colors.ink,
            ),
          ),
          if (!paid)
            Text(
              'این مبلغ هنوز پرداخت نشده است.',
              style: theme.textTheme.bodySmall,
            ),
        ],
      ),
    );
  }
}

class _LinesCard extends StatelessWidget {
  const _LinesCard({required this.order});

  final OrderReceipt order;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    return SsCard(
      title: 'جزئیات مبلغ',
      child: Column(
        children: [
          for (final line in order.lines)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: Text(
                      line.kind == 'tax'
                          ? 'مالیات بر ارزش افزوده'
                          : line.description,
                      style: theme.textTheme.bodySmall,
                    ),
                  ),
                  const SizedBox(width: 8),
                  Text(
                    formatToman(line.totalToman),
                    style: theme.textTheme.bodySmall,
                  ),
                ],
              ),
            ),
          Divider(height: 16, color: colors.line),
          Row(
            children: [
              Expanded(
                child: Text('مبلغ کل', style: theme.textTheme.bodyMedium),
              ),
              Text(
                formatToman(order.amountToman),
                style: theme.textTheme.bodyMedium?.copyWith(
                  color: colors.primaryDark,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _PaymentCard extends StatelessWidget {
  const _PaymentCard({required this.payment});

  final PaymentInfo payment;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return SsCard(
      title: 'پرداخت',
      child: Column(
        children: [
          _Row(label: 'درگاه', value: payment.gatewayLabel),
          if (payment.refId != null)
            _Row(
              label: 'شمارهٔ پیگیری بانک',
              value: toPersianDigits(payment.refId!),
              ltr: true,
            ),
          if (payment.cardPan != null)
            _Row(label: 'کارت', value: payment.cardPan!, ltr: true),
          if (payment.failureCode != null)
            _Row(label: 'کد خطا', value: payment.failureCode!, ltr: true),
          if (payment.failureCode != null)
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text(
                'اگر مبلغ کسر شده، دوباره پرداخت نکنید؛ با پشتیبانی تماس بگیرید.',
                style: theme.textTheme.bodySmall,
              ),
            ),
        ],
      ),
    );
  }
}

class _InvoiceCard extends ConsumerStatefulWidget {
  const _InvoiceCard({required this.invoice});

  final InvoiceInfo invoice;

  @override
  ConsumerState<_InvoiceCard> createState() => _InvoiceCardState();
}

class _InvoiceCardState extends ConsumerState<_InvoiceCard> {
  var _downloading = false;

  Future<void> _download() async {
    if (_downloading) return;
    setState(() => _downloading = true);
    try {
      final client = await ref.read(personalClientProvider.future);
      final bytes = await client.invoicePdf(widget.invoice.id);
      final dir = await getTemporaryDirectory();
      final safe = widget.invoice.number.replaceAll(
        RegExp('[^A-Za-z0-9._-]'),
        '-',
      );
      final file = File('${dir.path}/$safe.pdf');
      await file.writeAsBytes(bytes, flush: true);
      await SharePlus.instance.share(
        ShareParams(
          files: [XFile(file.path, mimeType: 'application/pdf')],
          title: 'فاکتور ${widget.invoice.number}',
        ),
      );
    } on Object catch (e) {
      if (mounted) {
        await SsToastHost.show(
          context,
          e is ApiException
              ? e.message
              : 'دریافت فاکتور ممکن نشد؛ اینترنت را بررسی کنید و دوباره تلاش کنید.',
        );
      }
    } finally {
      if (mounted) setState(() => _downloading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final invoice = widget.invoice;
    return SsCard(
      title: 'فاکتور',
      child: Column(
        children: [
          _Row(
            label: 'شمارهٔ فاکتور',
            value: toPersianDigits(invoice.number),
            ltr: true,
          ),
          if (invoice.issuedAt != null)
            _Row(
              label: 'تاریخ صدور',
              value: formatJalaliDay(invoice.issuedAt!.toLocal()),
            ),
          _Row(label: 'مبلغ بدون مالیات', value: formatToman(invoice.netToman)),
          _Row(
            label: 'مالیات (${toPersianDigits('${invoice.taxPercent}')}٪)',
            value: formatToman(invoice.taxToman),
          ),
          const SizedBox(height: 8),
          SizedBox(
            width: double.infinity,
            child: OutlinedButton.icon(
              onPressed: _downloading ? null : _download,
              icon: _downloading
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: SsProcessingMark(size: 16),
                    )
                  : const Icon(Icons.download_outlined),
              label: Text(
                _downloading ? 'در حال آماده‌سازی…' : 'دانلود فاکتور PDF',
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _Row extends StatelessWidget {
  const _Row({required this.label, required this.value, this.ltr = false});

  final String label;
  final String value;
  final bool ltr;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Row(
        children: [
          Expanded(child: Text(label, style: theme.textTheme.bodySmall)),
          const SizedBox(width: 8),
          Text(
            value,
            style: theme.textTheme.bodySmall,
            textDirection: ltr ? TextDirection.ltr : TextDirection.rtl,
          ),
        ],
      ),
    );
  }
}

String _receiptError(Object error) => switch (error) {
  ApiException(:final message) => message,
  _ => 'دریافت رسید ممکن نشد؛ اینترنت را بررسی کنید و دوباره تلاش کنید.',
};
