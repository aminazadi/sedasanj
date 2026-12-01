import 'dart:async';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_toast.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/api_client.dart';
import '../../../core/utils/format.dart';
import '../../account/application/account_providers.dart';
import '../../settings/application/connection_controller.dart';
import '../../catalog/application/catalog_providers.dart';
import '../../../core/platform/distribution.dart';
import '../data/billing_models.dart';
import '../store_purchase.dart';
import '../store_purchase_store.dart';
import '../store_sdk.dart';

String _errorText(Object error) => error is ApiException
    ? error.message
    : error is StateError
    ? error.message
    : 'ارتباط با سرور برقرار نشد؛ اینترنت را بررسی کنید و دوباره تلاش کنید.';

/// Error codes that have a help article use the `JN-…` shape; internal
/// snake_case codes do not, so we do not link them to a dead page.
String? _helpCode(Object error) {
  if (error is! ApiException) return null;
  final code = error.code;
  if (code == null) return null;
  return RegExp(r'^[A-Z]{2,}-[A-Z0-9-]+$').hasMatch(code) ? code : null;
}

/// Opens the payment page; the bank returns to the result page, which confirms the order.
typedef PaymentLauncher = Future<bool> Function(Uri url);

Future<bool> _launch(Uri url) =>
    launchUrl(url, mode: LaunchMode.externalApplication);

/// Hours left, the plans and token packs; buying opens the bank page in the browser.
class PlansScreen extends ConsumerStatefulWidget {
  PlansScreen({
    super.key,
    this.launcher = _launch,
    bool? canBuy,
    StoreBillingSdk? storeSdk,
    this.storeChannel,
  }) : canBuy = canBuy ?? !Platform.isIOS,
       storeSdk = storeSdk ?? currentStoreSdk;

  final PaymentLauncher launcher;

  /// Buying is hidden on iOS: Apple restricts paying outside the app for digital
  /// goods, so the iOS app only shows the plan; buying happens on Android or
  /// the web. ⚠ Needs a decision before an App Store release.
  final bool canBuy;

  /// Set in the Bazaar and Myket builds: purchases go through the store's own payment sheet
  /// and the server verifies them, instead of the bank page.
  final StoreBillingSdk? storeSdk;
  final String? storeChannel;

  @override
  ConsumerState<PlansScreen> createState() => _PlansScreenState();
}

class _PlansScreenState extends ConsumerState<PlansScreen>
    with WidgetsBindingObserver {
  bool _busy = false;
  final _pending = SecurePendingPurchaseStore();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    Future<void>.microtask(_retryPending);
  }

  /// A purchase paid earlier may have failed confirmation; finish it before
  /// the person considers buying again.
  Future<void> _retryPending() async {
    final sdk = widget.storeSdk;
    if (sdk == null) return;
    try {
      final client = await ref.read(personalClientProvider.future);
      final done = await retryPendingPurchase(
        api: client,
        sdk: sdk,
        pending: _pending,
      );
      if (!done) return;
      _paidDone();
      if (mounted) {
        await SsToastHost.show(
          context,
          'خرید قبلی تأیید شد؛ ساعت‌ها اضافه شد.',
        );
      }
    } on Object {
      // Still stored: the next start or plan visit tries again.
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    // Coming back from the bank without the result deep link (for example a
    // cancelled page) still refreshes the numbers the person is looking at.
    if (state == AppLifecycleState.resumed) _refreshBalance();
  }

  void _refreshBalance() {
    ref
      ..invalidate(usageProvider)
      ..invalidate(personalProfileProvider)
      ..invalidate(subscriptionProvider);
  }

  Future<void> _stopRenewal() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialog) => AlertDialog(
        title: const Text('لغو تمدید اشتراک'),
        content: const Text(
          'ساعت‌های همین دوره تا پایان آن قابل استفاده می‌مانند، اما دورهٔ بعد '
          'شارژ نمی‌شود و مبلغی کسر نخواهد شد. هر زمان می‌توانید تمدید را '
          'دوباره فعال کنید.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialog).pop(false),
            child: const Text('بی‌خیال'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialog).pop(true),
            child: const Text('لغو تمدید'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    try {
      final client = await ref.read(personalClientProvider.future);
      await client.cancelSubscription();
      ref.invalidate(subscriptionProvider);
      if (!mounted) return;
      await SsToastHost.show(
        context,
        'تمدید در پایان دوره لغو شد؛ تا آن زمان ساعت‌ها قابل استفاده‌اند.',
      );
    } on Object catch (error) {
      if (!mounted) return;
      await SsToastHost.show(context, _errorText(error));
    }
  }

  Future<void> _resumeRenewal() async {
    try {
      final client = await ref.read(personalClientProvider.future);
      await client.resumeSubscription();
      ref.invalidate(subscriptionProvider);
      if (!mounted) return;
      await SsToastHost.show(context, 'تمدید دوباره فعال شد.');
    } on Object catch (error) {
      if (!mounted) return;
      await SsToastHost.show(context, _errorText(error));
    }
  }

  Future<void> _schedulePlan(String code, String name) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialog) => AlertDialog(
        title: Text('پلن بعدی: $name'),
        content: const Text(
          'این انتخاب از دورهٔ بعد اعمال می‌شود و همین حالا مبلغی کسر نمی‌شود. '
          'ساعت‌های دورهٔ فعلی تا پایان آن قابل استفاده می‌مانند. برای شروع '
          'دورهٔ بعد، تمدید را خودتان انجام می‌دهید.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialog).pop(false),
            child: const Text('بی‌خیال'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialog).pop(true),
            child: const Text('ثبت پلن بعدی'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() => _busy = true);
    try {
      final client = await ref.read(personalClientProvider.future);
      await client.changePlan(code);
      ref.invalidate(subscriptionProvider);
      if (!mounted) return;
      await SsToastHost.show(
        context,
        'پلن بعدی ثبت شد؛ از دورهٔ بعد اعمال می‌شود.',
      );
    } on Object catch (error) {
      if (!mounted) return;
      await SsToastHost.show(context, _errorText(error));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _cancelPlanChange() async {
    setState(() => _busy = true);
    try {
      final client = await ref.read(personalClientProvider.future);
      await client.cancelPlanChange();
      ref.invalidate(subscriptionProvider);
      if (!mounted) return;
      await SsToastHost.show(context, 'تغییر پلن لغو شد.');
    } on Object catch (error) {
      if (!mounted) return;
      await SsToastHost.show(context, _errorText(error));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _paidDone() {
    ref
      ..invalidate(usageProvider)
      ..invalidate(plansProvider)
      ..invalidate(personalProfileProvider)
      ..invalidate(subscriptionProvider);
  }

  Future<void> _buy({
    String? planCode,
    String? packageId,
    required String title,
    required int basePriceToman,
  }) async {
    if (_busy) return;
    setState(() => _busy = true);
    try {
      final client = await ref.read(personalClientProvider.future);
      final sdk = widget.storeSdk;
      if (sdk != null) {
        final result = await buyFromStore(
          api: client,
          sdk: sdk,
          store: widget.storeChannel ?? kStoreChannel,
          pending: _pending,
          planCode: planCode,
          packageId: packageId,
        );
        if (result.activated) {
          _paidDone();
          if (mounted) {
            await SsToastHost.show(context, 'خرید تأیید شد؛ ساعت‌ها اضافه شد.');
          }
        }
        return;
      }
      final key = 'jn-${DateTime.now().microsecondsSinceEpoch}';
      final created = await client.createPurchaseOrder(
        planCode: planCode,
        packageId: packageId,
        idempotencyKey: key,
      );
      if (!mounted) return;
      final methods = (await client.paymentMethods(
        amountToman: created.amountToman,
      )).where((method) => method.available).toList();
      if (!mounted) return;
      if (methods.isEmpty) {
        await SsToastHost.show(
          context,
          'در حال حاضر هیچ درگاه پرداختی برای این مبلغ فعال نیست؛ بعداً دوباره تلاش کنید یا با پشتیبانی تماس بگیرید.',
        );
        return;
      }
      final confirmed = await showDialog<({String? gateway})>(
        context: context,
        builder: (context) => _PurchaseSheet(
          title: title,
          basePriceToman: basePriceToman,
          totalToman: created.amountToman,
          methods: methods,
        ),
      );
      if (confirmed == null || !mounted) return;
      final payUrl = await client.payPurchaseOrder(
        created.orderId,
        gateway: confirmed.gateway,
      );
      final opened = await widget.launcher(Uri.parse(payUrl));
      if (!opened) {
        if (mounted) {
          await SsToastHost.show(
            context,
            'صفحهٔ پرداخت باز نشد؛ مرورگر گوشی را بررسی کنید و دوباره تلاش کنید.',
          );
        }
        return;
      }
      if (!mounted) return;
      await SsToastHost.show(
        context,
        'پس از پرداخت، خودکار به اپ برمی‌گردید و نتیجه را می‌بینید.',
      );
    } on Object catch (error) {
      if (mounted) await SsToastHost.show(context, _errorText(error));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  /// Plans and packs are public, so anyone can look; only buying needs an account. A signed-out
  /// user who taps a buy button is sent to sign in and comes back to this screen.
  void _select({
    required bool personal,
    String? planCode,
    String? packageId,
    required String title,
    required int basePriceToman,
  }) {
    if (!personal) {
      unawaited(
        SsToastHost.show(context, 'برای خرید ابتدا وارد حساب خود شوید.'),
      );
      context.push('/login?back=1');
      return;
    }
    _buy(
      planCode: planCode,
      packageId: packageId,
      title: title,
      basePriceToman: basePriceToman,
    );
  }

  @override
  Widget build(BuildContext context) {
    final personal =
        ref.watch(connectionControllerProvider).value?.connection?.personal ??
        false;
    final plans = ref.watch(plansProvider);
    final packs = ref.watch(tokenPackagesProvider);
    final subscription = personal
        ? ref.watch(subscriptionProvider)
        : const AsyncValue<SubscriptionInfo>.data(
            SubscriptionInfo(status: 'missing'),
          );
    final current = subscription.value;
    final canBuy = widget.canBuy;
    return Scaffold(
      appBar: SsAppBar(title: const Text('پلن و مصرف')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (personal)
            ref
                .watch(usageProvider)
                .when(
                  loading: () => const _LoadingCard(),
                  error: (e, _) => _ErrorCard(
                    message: _errorText(e),
                    helpCode: _helpCode(e),
                    onRetry: () => ref.invalidate(usageProvider),
                  ),
                  data: (u) =>
                      _UsageCard(usage: u, subscription: subscription.value),
                )
          else
            const _SignedOutCard(),
          if (personal)
            subscription.when(
              loading: () => const SizedBox.shrink(),
              error: (_, __) => const SizedBox.shrink(),
              data: (s) => s.missing
                  ? const SizedBox.shrink()
                  : Padding(
                      padding: const EdgeInsets.only(top: 12),
                      child: _SubscriptionCard(
                        subscription: s,
                        canBuy: canBuy,
                        busy: _busy,
                        onRenew: s.canRenew && s.planCode != null
                            ? () {
                                final nextCode = s.nextPlanCode;
                                final catalogue = ref
                                    .read(plansProvider)
                                    .value
                                    ?.plans;
                                PlanInfo? nextPlan;
                                if (nextCode != null && catalogue != null) {
                                  for (final p in catalogue) {
                                    if (p.code == nextCode) nextPlan = p;
                                  }
                                }
                                _buy(
                                  planCode: nextCode ?? s.planCode,
                                  title:
                                      'تمدید ${nextPlan?.name ?? s.planName ?? 'پلن'}',
                                  basePriceToman:
                                      nextPlan?.monthlyPriceToman ??
                                      s.renewPriceToman,
                                );
                              }
                            : null,
                        onCancelChange: s.nextPlanCode != null
                            ? _cancelPlanChange
                            : null,
                        onStopRenewal: s.usable && !s.cancelAtPeriodEnd
                            ? _stopRenewal
                            : null,
                        onResumeRenewal: s.cancelAtPeriodEnd
                            ? _resumeRenewal
                            : null,
                      ),
                    ),
            ),
          const SizedBox(height: 24),
          const _SectionHeading(
            title: 'پلن‌ها',
            caption:
                'ساعت‌های هر پلن برای یک دورهٔ یک‌ماهه است و با تمدید دورهٔ بعد شارژ می‌شود.',
          ),
          plans.when(
            loading: () => const _LoadingCard(),
            error: (e, _) => _ErrorCard(
              message: _errorText(e),
              helpCode: _helpCode(e),
              onRetry: () => ref.invalidate(plansProvider),
            ),
            data: (p) => Column(
              children: [
                if (p.free != null)
                  _PlanCard(
                    plan: p.free!,
                    busy: _busy,
                    current: current?.planCode == p.free!.code,
                    onChoose: null,
                  ),
                for (final plan in p.plans)
                  _PlanCard(
                    plan: plan,
                    busy: _busy,
                    current: current?.planCode == plan.code,
                    next: current?.nextPlanCode == plan.code,
                    onChoose:
                        plan.buyable &&
                            canBuy &&
                            (current == null ||
                                current.missing ||
                                current.planCode == plan.code)
                        ? () => _select(
                            personal: personal,
                            planCode: plan.code,
                            title: plan.name,
                            basePriceToman: plan.monthlyPriceToman,
                          )
                        : null,
                    onSchedule:
                        plan.buyable &&
                            canBuy &&
                            current != null &&
                            !current.missing &&
                            current.planCode != plan.code &&
                            current.nextPlanCode != plan.code
                        ? () => _schedulePlan(plan.code, plan.name)
                        : null,
                  ),
              ],
            ),
          ),
          const SizedBox(height: 12),
          const _SectionHeading(
            title: 'ساعت اضافه',
            caption:
                'پس از ساعت‌های ماهانه مصرف می‌شود و تمام نمی‌شود مگر با استفاده.',
          ),
          packs.when(
            loading: () => const _LoadingCard(),
            error: (e, _) => _ErrorCard(
              message: _errorText(e),
              helpCode: _helpCode(e),
              onRetry: () => ref.invalidate(tokenPackagesProvider),
            ),
            data: (items) => items.isEmpty
                ? const SsCard(
                    child: Text('فعلاً بستهٔ ساعت اضافه‌ای در دسترس نیست.'),
                  )
                : LayoutBuilder(
                    builder: (context, constraints) {
                      const gap = 12.0;
                      final width = (constraints.maxWidth - gap) / 2;
                      return Wrap(
                        spacing: gap,
                        runSpacing: gap,
                        children: [
                          for (final pack in items)
                            SizedBox(
                              width: width,
                              child: _PackTile(
                                pack: pack,
                                busy: _busy,
                                onChoose: canBuy
                                    ? () => _select(
                                        personal: personal,
                                        packageId: pack.id,
                                        title:
                                            '${formatHours(pack.hours)} ساعت اضافه',
                                        basePriceToman: pack.priceToman,
                                      )
                                    : null,
                              ),
                            ),
                        ],
                      );
                    },
                  ),
          ),
          const SizedBox(height: 20),
          if (!canBuy)
            const Padding(
              padding: EdgeInsets.only(bottom: 8),
              child: Text(
                'خرید پلن و ساعت اضافه در نسخهٔ iOS فعال نیست؛ از نسخهٔ اندروید یا وب خرید کنید. حساب شما همه‌جا یکی است.',
              ),
            ),
          Text(
            'ساعت‌ها تقریبی‌اند و از روی مصرف واقعی هوش مصنوعی حساب می‌شوند.',
            style: Theme.of(context).textTheme.bodySmall,
          ),
        ],
      ),
    );
  }
}

/// A section's title with a one-line caption under it.
class _SectionHeading extends StatelessWidget {
  const _SectionHeading({required this.title, required this.caption});

  final String title;
  final String caption;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: theme.textTheme.titleMedium?.copyWith(color: colors.primary),
          ),
          const SizedBox(height: 2),
          Text(
            caption,
            style: theme.textTheme.bodySmall?.copyWith(color: colors.neutral),
          ),
        ],
      ),
    );
  }
}

class _LoadingCard extends StatelessWidget {
  const _LoadingCard();

  @override
  Widget build(BuildContext context) => const Padding(
    padding: EdgeInsets.only(bottom: 12),
    child: SsCard(
      child: SizedBox(
        height: 72,
        child: Center(child: SsProcessingMark(size: 28)),
      ),
    ),
  );
}

/// A failed load, with the reason and a retry (every error names an action).
class _ErrorCard extends StatelessWidget {
  const _ErrorCard({
    required this.message,
    required this.onRetry,
    this.helpCode,
  });

  final String message;
  final VoidCallback onRetry;
  final String? helpCode;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: SsCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Icon(
                Icons.cloud_off_outlined,
                size: 22,
                color: SsColors.of(context).danger,
              ),
              const SizedBox(width: 10),
              Expanded(child: Text(message)),
            ],
          ),
          if (helpCode != null) ...[
            const SizedBox(height: 8),
            TextButton.icon(
              onPressed: () => context.push('/help/errors/$helpCode'),
              icon: const Icon(Icons.menu_book_outlined, size: 18),
              label: Text('توضیح کد $helpCode'),
            ),
          ],
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: onRetry,
            icon: const Icon(Icons.refresh, size: 18),
            label: const Text('تلاش دوباره'),
          ),
        ],
      ),
    ),
  );
}

/// Shown instead of the usage card while signed out: browsing is open, buying needs an account.
class _SignedOutCard extends StatelessWidget {
  const _SignedOutCard();

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    return SsCard(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          Container(
            width: 48,
            height: 48,
            decoration: BoxDecoration(
              color: colors.selected,
              borderRadius: BorderRadius.circular(8),
            ),
            child: Icon(Icons.auto_awesome, color: colors.primary),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'پلن مناسب خود را ببینید',
                  style: theme.textTheme.titleSmall,
                ),
                const SizedBox(height: 2),
                Text(
                  'برای خرید و دیدن میزان مصرف، وارد حساب شوید.',
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: colors.neutral,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// Confirms the server-computed total before the bank page opens. The person
/// must see the exact amount (tax included) and know nothing renews by itself.
class _PurchaseSheet extends StatefulWidget {
  const _PurchaseSheet({
    required this.title,
    required this.basePriceToman,
    required this.totalToman,
    required this.methods,
  });

  final String title;
  final int basePriceToman;
  final int totalToman;
  final List<PaymentMethodInfo> methods;

  @override
  State<_PurchaseSheet> createState() => _PurchaseSheetState();
}

class _PurchaseSheetState extends State<_PurchaseSheet> {
  String? _gateway;

  @override
  void initState() {
    super.initState();
    _gateway = widget.methods.first.code;
  }

  Widget _row(
    BuildContext context,
    String label,
    String value, {
    bool strong = false,
  }) {
    final theme = Theme.of(context);
    final style = strong
        ? theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)
        : theme.textTheme.bodyMedium;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Row(
        children: [
          Expanded(child: Text(label, style: style)),
          Text(value, style: style),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    final tax = (widget.totalToman - widget.basePriceToman)
        .clamp(0, widget.totalToman)
        .toInt();
    return AlertDialog(
      title: Text(
        'تأیید خرید',
        style: theme.textTheme.titleMedium?.copyWith(color: colors.primary),
      ),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(widget.title, style: theme.textTheme.titleSmall),
            const SizedBox(height: 10),
            _row(context, 'جمع سفارش', formatToman(widget.basePriceToman)),
            if (tax > 0)
              _row(context, 'مالیات بر ارزش افزوده', formatToman(tax)),
            Divider(height: 18, color: colors.line),
            _row(
              context,
              'مبلغ قابل پرداخت',
              formatToman(widget.totalToman),
              strong: true,
            ),
            const SizedBox(height: 12),
            Text('روش پرداخت', style: theme.textTheme.titleSmall),
            const SizedBox(height: 6),
            Wrap(
              spacing: 8,
              runSpacing: 6,
              children: [
                for (final method in widget.methods)
                  ChoiceChip(
                    label: Text(
                      method.sandbox ? '${method.name} (آزمایشی)' : method.name,
                    ),
                    selected: _gateway == method.code,
                    onSelected: (_) => setState(() => _gateway = method.code),
                  ),
              ],
            ),
            const SizedBox(height: 10),
            Text(
              'پرداخت در صفحهٔ بانک انجام می‌شود. تمدید خودکار فعال نیست و مبلغی بدون تأیید شما کسر نمی‌شود.',
              style: theme.textTheme.bodySmall?.copyWith(color: colors.neutral),
            ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('انصراف'),
        ),
        FilledButton(
          onPressed: _gateway == null
              ? null
              : () => Navigator.pop(context, (gateway: _gateway)),
          child: const Text('پرداخت'),
        ),
      ],
    );
  }
}

class _UsageCard extends StatelessWidget {
  const _UsageCard({required this.usage, this.subscription});

  final UsageInfo usage;
  final SubscriptionInfo? subscription;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    final forecast = subscription == null
        ? null
        : UsageForecast.between(usage, subscription!);
    if (usage.unlimited) {
      return SsCard(
        child: Row(
          children: [
            Icon(Icons.all_inclusive, size: 36, color: colors.primary),
            const SizedBox(width: 14),
            Expanded(
              child: Text(
                'پلن شما محدودیت ساعتی ندارد.',
                style: theme.textTheme.titleSmall,
              ),
            ),
          ],
        ),
      );
    }
    final fraction = usage.planHours <= 0
        ? 0.0
        : (usage.planRemainingHours / usage.planHours).clamp(0.0, 1.0);
    final resets = usage.resetsAt?.toLocal();
    final tone = usage.exhausted ? colors.danger : colors.primary;
    return SsCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              SizedBox(
                width: 92,
                height: 92,
                child: Stack(
                  alignment: Alignment.center,
                  children: [
                    SizedBox.expand(
                      child: CircularProgressIndicator(
                        value: fraction,
                        strokeWidth: 9,
                        strokeCap: StrokeCap.round,
                        color: tone,
                        backgroundColor: colors.selected,
                      ),
                    ),
                    Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          formatHours(usage.remainingHours),
                          style: theme.textTheme.titleLarge?.copyWith(
                            color: tone,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        Text('ساعت', style: theme.textTheme.bodySmall),
                      ],
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'حدود ${formatHours(usage.remainingHours)} ساعت جلسه باقی مانده',
                      style: theme.textTheme.titleSmall,
                    ),
                    const SizedBox(height: 6),
                    Text(
                      'سهمیهٔ این ماه: ${formatHours(usage.planRemainingHours)} از '
                      '${formatHours(usage.planHours)} ساعت',
                      style: theme.textTheme.bodySmall,
                    ),
                    if (usage.bonusHours > 0)
                      Text(
                        'ساعت اضافه: ${formatHours(usage.bonusHours)}',
                        style: theme.textTheme.bodySmall,
                      ),
                  ],
                ),
              ),
            ],
          ),
          if (resets != null) ...[
            const SizedBox(height: 12),
            Divider(height: 1, color: colors.line),
            const SizedBox(height: 10),
            Row(
              children: [
                Icon(Icons.event_repeat, size: 16, color: colors.neutral),
                const SizedBox(width: 6),
                Text(
                  'پایان دورهٔ فعلی: ${formatJalaliDay(resets)}',
                  style: theme.textTheme.bodySmall,
                ),
              ],
            ),
          ],
          if (forecast != null) ...[
            const SizedBox(height: 10),
            Row(
              children: [
                Icon(
                  forecast.runsOutEarly
                      ? Icons.trending_down
                      : Icons.trending_up,
                  size: 16,
                  color: forecast.runsOutEarly
                      ? colors.warning
                      : colors.neutral,
                ),
                const SizedBox(width: 6),
                Expanded(
                  child: Text(
                    forecast.runsOutEarly
                        ? 'با مصرف فعلی (روزی ${formatHours(forecast.dailyHours)} ساعت)، '
                              'اعتبار تا حدود ${formatCount(forecast.daysToEmpty)} روز دیگر '
                              'تمام می‌شود؛ ${formatCount(forecast.daysLeft)} روز از دوره باقی است.'
                        : 'با مصرف فعلی، اعتبار تا پایان دوره کافی است.',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: forecast.runsOutEarly ? colors.warning : null,
                    ),
                  ),
                ),
              ],
            ),
          ],
          if (usage.exhausted)
            Padding(
              padding: const EdgeInsets.only(top: 10),
              child: Text(
                'ساعت‌هایتان تمام شده است؛ پلن را ارتقا دهید یا ساعت اضافه بخرید.',
                style: TextStyle(color: colors.danger),
              ),
            ),
        ],
      ),
    );
  }
}

/// One big number with its caption under it.
class _Figure extends StatelessWidget {
  const _Figure({required this.value, required this.caption});

  final String value;
  final String caption;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          value,
          style: theme.textTheme.titleLarge?.copyWith(
            color: SsColors.of(context).primary,
            fontWeight: FontWeight.w700,
          ),
        ),
        Text(
          caption,
          style: theme.textTheme.bodySmall?.copyWith(
            color: SsColors.of(context).neutral,
          ),
        ),
      ],
    );
  }
}

/// The current term, its end and the fact that renewal is manual.
class _SubscriptionCard extends StatelessWidget {
  const _SubscriptionCard({
    required this.subscription,
    required this.canBuy,
    required this.busy,
    this.onRenew,
    this.onStopRenewal,
    this.onResumeRenewal,
    this.onCancelChange,
  });

  final SubscriptionInfo subscription;
  final bool canBuy;
  final bool busy;
  final VoidCallback? onRenew;
  final Future<void> Function()? onStopRenewal;
  final Future<void> Function()? onResumeRenewal;
  final Future<void> Function()? onCancelChange;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    final end = subscription.periodEnd?.toLocal();
    // A perpetual plan (the free one) has no end date and no days left to count.
    final days = subscription.perpetual ? null : subscription.daysLeft;
    final ended =
        !subscription.perpetual &&
        (subscription.status == 'expired' ||
            subscription.status == 'canceled' ||
            (days != null && days <= 0));
    final needsRenewal =
        subscription.inGrace || ended || (days != null && days <= 5);
    final tone = switch (subscription.status) {
      'active' || 'trialing' => colors.success,
      'grace' => colors.warning,
      'expired' || 'canceled' => colors.danger,
      _ => colors.neutral,
    };
    final date = end == null ? null : formatJalaliDay(end);
    final detail = subscription.perpetual
        ? 'این پلن تاریخ پایان ندارد و همیشه فعال است.'
        : subscription.inGrace
        ? date == null
              ? 'مهلت تمدید فعال است'
              : 'مهلت تمدید تا $date'
        : ended
        ? date == null
              ? 'دورهٔ اشتراک تمام شده است'
              : 'دوره در $date تمام شد'
        : [
            if (date != null) 'پایان دوره: $date',
            if (days != null) '${toPersianDigits('$days')} روز باقی مانده',
          ].join(' · ');

    return SsCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              Icon(Icons.event_repeat, size: 20, color: tone),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  subscription.planName ?? 'اشتراک ماهانه',
                  style: theme.textTheme.titleSmall,
                ),
              ),
              SsBadge(subscription.statusLabel, color: tone),
            ],
          ),
          const SizedBox(height: 8),
          Text(detail, style: theme.textTheme.bodySmall),
          if (subscription.cancelAtPeriodEnd)
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text(
                'اشتراک در پایان دورهٔ فعلی لغو می‌شود و تمدید نخواهد شد.',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: colors.warning,
                ),
              ),
            ),
          if (subscription.nextPlanCode != null) ...[
            const SizedBox(height: 6),
            Text(
              [
                'پلن بعدی: ${subscription.nextPlanName ?? subscription.nextPlanCode}',
                if (subscription.nextPlanEffectiveAt != null)
                  'از ${formatJalaliDay(subscription.nextPlanEffectiveAt!.toLocal())}',
              ].join(' · '),
              style: theme.textTheme.bodySmall?.copyWith(color: colors.primary),
            ),
            if (onCancelChange != null)
              Align(
                alignment: AlignmentDirectional.centerStart,
                child: TextButton(
                  onPressed: busy ? null : () => onCancelChange!(),
                  child: const Text('لغو تغییر پلن'),
                ),
              ),
          ],
          if (needsRenewal) ...[
            const SizedBox(height: 8),
            Text(
              subscription.inGrace
                  ? 'برای ادامهٔ استفاده، اشتراک را تمدید کنید.'
                  : 'با پایان دوره، ساعت‌های ماهانهٔ پلن شارژ نمی‌شوند تا خودتان تمدید کنید.',
              style: theme.textTheme.bodySmall,
            ),
            if (onRenew != null && canBuy) ...[
              const SizedBox(height: 10),
              FilledButton(
                onPressed: busy ? null : onRenew,
                child: Text(
                  'تمدید یک ماه · ${formatToman(subscription.renewPriceToman)}',
                ),
              ),
            ],
          ] else
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text(
                'تمدید خودکار ندارد؛ در پایان دوره خودتان تمدید می‌کنید.',
                style: theme.textTheme.bodySmall?.copyWith(
                  color: colors.neutral,
                ),
              ),
            ),
          if (onStopRenewal != null)
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: TextButton(
                onPressed: busy ? null : () => onStopRenewal!(),
                child: const Text('لغو تمدید در پایان دوره'),
              ),
            ),
          if (onResumeRenewal != null)
            Align(
              alignment: AlignmentDirectional.centerStart,
              child: TextButton(
                onPressed: busy ? null : () => onResumeRenewal!(),
                child: const Text('فعال‌کردن دوبارهٔ تمدید'),
              ),
            ),
        ],
      ),
    );
  }
}

class _PlanCard extends StatelessWidget {
  const _PlanCard({
    required this.plan,
    required this.busy,
    required this.current,
    required this.onChoose,
    this.next = false,
    this.onSchedule,
  });

  final PlanInfo plan;
  final bool busy;

  /// The person already has this plan; buying it again renews the term.
  final bool current;

  /// The plan chosen for the next term, applied when the person renews.
  final bool next;

  /// Null: no buy button (the free plan, a plan that is not for sale, or iOS).
  final VoidCallback? onChoose;

  /// Null: there is no active term to schedule this plan after.
  final VoidCallback? onSchedule;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    final hours = plan.monthlyHours;
    final free = plan.monthlyPriceToman == 0;
    final perHour = !free && hours != null && hours > 0
        ? (plan.monthlyPriceToman / hours).round()
        : null;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: SsCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(plan.name, style: theme.textTheme.titleMedium),
                ),
                if (current) const SsBadge('پلن فعلی'),
                if (next) ...[
                  const SizedBox(width: 6),
                  const SsBadge('پلن بعدی'),
                ],
              ],
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: _Figure(
                    value: hours == null ? 'نامحدود' : formatHours(hours),
                    caption: 'ساعت جلسه در ماه',
                  ),
                ),
                Container(
                  width: 1,
                  height: 40,
                  color: SsColors.of(context).line,
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: _Figure(
                    value: free
                        ? 'رایگان'
                        : formatToman(plan.monthlyPriceToman),
                    caption: free ? 'بدون هزینه' : 'در ماه',
                  ),
                ),
              ],
            ),
            if (perHour != null)
              Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Text(
                  'هر ساعت حدود ${formatToman(perHour)}',
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: colors.neutral,
                  ),
                ),
              ),
            if (onChoose != null || onSchedule != null) ...[
              const SizedBox(height: 14),
              if (onChoose != null)
                FilledButton(
                  onPressed: busy ? null : onChoose,
                  child: Text(current ? 'تمدید یک ماه' : 'خرید'),
                )
              else
                OutlinedButton(
                  onPressed: busy ? null : onSchedule,
                  child: const Text('انتخاب برای دورهٔ بعد'),
                ),
            ],
          ],
        ),
      ),
    );
  }
}

class _PackTile extends StatelessWidget {
  const _PackTile({
    required this.pack,
    required this.busy,
    required this.onChoose,
  });

  final PackInfo pack;
  final bool busy;

  /// Null on iOS: the price is shown without a button.
  final VoidCallback? onChoose;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    final price = formatToman(pack.priceToman);
    return SsCard(
      padding: const EdgeInsets.all(14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Icon(Icons.bolt, color: colors.accent, size: 26),
          const SizedBox(height: 4),
          Text(
            formatHours(pack.hours),
            textAlign: TextAlign.center,
            style: theme.textTheme.headlineSmall?.copyWith(
              color: colors.primary,
              fontWeight: FontWeight.w700,
            ),
          ),
          Text(
            'ساعت اضافه',
            textAlign: TextAlign.center,
            style: theme.textTheme.bodySmall?.copyWith(color: colors.neutral),
          ),
          const SizedBox(height: 12),
          if (onChoose != null)
            FilledButton(onPressed: busy ? null : onChoose, child: Text(price))
          else
            Text(
              price,
              textAlign: TextAlign.center,
              style: theme.textTheme.titleSmall,
            ),
        ],
      ),
    );
  }
}
