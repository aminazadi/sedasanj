/// Usage, plans, token packs, badges and invites of a personal account, as the server sends them.
library;

double _hours(Object? value) => (value as num?)?.toDouble() ?? 0;

/// "About N hours of meetings left" (real LLM tokens, shown as hours by the server).
class UsageInfo {
  const UsageInfo({
    required this.unlimited,
    this.planHours = 0,
    this.usedHours = 0,
    this.planRemainingHours = 0,
    this.bonusHours = 0,
    this.remainingHours = 0,
    this.exhausted = false,
    this.resetsAt,
  });

  factory UsageInfo.fromJson(Map<String, dynamic> json) => UsageInfo(
    unlimited: json['unlimited'] == true,
    planHours: _hours(json['plan_hours']),
    usedHours: _hours(json['used_hours']),
    planRemainingHours: _hours(json['plan_remaining_hours']),
    bonusHours: _hours(json['bonus_hours']),
    remainingHours: _hours(json['remaining_hours']),
    exhausted: json['exhausted'] == true,
    resetsAt: json['resets_at'] is String
        ? DateTime.tryParse(json['resets_at'] as String)
        : null,
  );

  final bool unlimited;
  final double planHours;
  final double usedHours;

  /// Left of this month's plan allowance.
  final double planRemainingHours;

  /// Bought or gift tokens, used after the monthly allowance.
  final double bonusHours;
  final double remainingHours;
  final bool exhausted;
  final DateTime? resetsAt;

  /// Total processing time left (plan allowance plus bought/gift hours), kept
  /// consistent with the two components the UI also shows separately.
  double get totalRemainingHours {
    final sum = planRemainingHours + bonusHours;
    return sum > 0 ? sum : remainingHours;
  }
}

class PlanInfo {
  const PlanInfo({
    required this.code,
    required this.name,
    required this.monthlyPriceToman,
    required this.monthlyHours,
    required this.buyable,
  });

  factory PlanInfo.fromJson(Map<String, dynamic> json) => PlanInfo(
    code: json['code'] as String,
    name: json['name'] as String,
    monthlyPriceToman: (json['monthly_price_toman'] as num?)?.toInt() ?? 0,
    monthlyHours: (json['monthly_hours'] as num?)?.toDouble(),
    buyable: json['buyable'] == true,
  );

  final String code;
  final String name;
  final int monthlyPriceToman;
  final double? monthlyHours;
  final bool buyable;
}

class PlansResult {
  const PlansResult({required this.free, required this.plans});

  factory PlansResult.fromJson(Map<String, dynamic> json) => PlansResult(
    free: json['free'] is Map
        ? PlanInfo.fromJson(json['free'] as Map<String, dynamic>)
        : null,
    plans: [
      for (final raw in (json['plans'] as List? ?? const []))
        PlanInfo.fromJson(raw as Map<String, dynamic>),
    ],
  );

  final PlanInfo? free;
  final List<PlanInfo> plans;
}

class PackInfo {
  const PackInfo({
    required this.id,
    required this.name,
    required this.hours,
    required this.priceToman,
  });

  factory PackInfo.fromJson(Map<String, dynamic> json) => PackInfo(
    id: json['id'] as String,
    name: json['name'] as String,
    hours: _hours(json['hours']),
    priceToman: (json['price_toman'] as num?)?.toInt() ?? 0,
  );

  final String id;
  final String name;
  final double hours;
  final int priceToman;
}

class OrderStatus {
  const OrderStatus({required this.status});

  final String status;

  bool get paid => status == 'paid';
  bool get closed => status == 'canceled' || status == 'failed';
}

/// The personal account's current term and what the next manual renewal costs.
/// Nothing renews by itself: [periodEnd] is when the plan hours stop until the
/// person pays again.
class SubscriptionInfo {
  const SubscriptionInfo({
    required this.status,
    this.planCode,
    this.planName,
    this.billingPeriod,
    this.periodStart,
    this.periodEnd,
    this.perpetual = false,
    this.daysLeft,
    this.cancelAtPeriodEnd = false,
    this.renewPriceToman = 0,
    this.canRenew = false,
    this.monthlyHours = 0,
    this.nextPlanCode,
    this.nextPlanName,
    this.nextPlanEffectiveAt,
  });

  factory SubscriptionInfo.fromJson(Map<String, dynamic> json) {
    final plan = json['plan'] as Map?;
    final next = json['next_plan'] as Map?;
    return SubscriptionInfo(
      status: (json['status'] ?? 'missing') as String,
      planCode: plan?['code'] as String?,
      planName: plan?['name'] as String?,
      billingPeriod: json['billing_period'] as String?,
      periodStart: json['period_start'] is String
          ? DateTime.tryParse(json['period_start'] as String)
          : null,
      periodEnd: json['period_end'] is String
          ? DateTime.tryParse(json['period_end'] as String)
          : null,
      // The free plan never ends; the server says so instead of sending a sentinel date.
      perpetual: json['perpetual'] == true,
      daysLeft: (json['days_left'] as num?)?.toInt(),
      cancelAtPeriodEnd: json['cancel_at_period_end'] == true,
      renewPriceToman: (json['renew_price_toman'] as num?)?.toInt() ?? 0,
      canRenew: json['can_renew'] == true,
      monthlyHours: _hours(json['monthly_hours']),
      nextPlanCode: next?['code'] as String?,
      nextPlanName: next?['name'] as String?,
      nextPlanEffectiveAt: next?['effective_at'] is String
          ? DateTime.tryParse(next!['effective_at'] as String)
          : null,
    );
  }

  final String status;
  final String? planCode;
  final String? planName;
  final String? billingPeriod;
  final DateTime? periodStart;
  final DateTime? periodEnd;

  /// The term has no end date: the free plan stays until the person buys another.
  final bool perpetual;
  final int? daysLeft;
  final bool cancelAtPeriodEnd;
  final int renewPriceToman;
  final bool canRenew;
  final double monthlyHours;

  /// The plan chosen for the next term, applied only when that term is paid.
  final String? nextPlanCode;
  final String? nextPlanName;
  final DateTime? nextPlanEffectiveAt;

  bool get missing => status == 'missing';
  bool get usable => status == 'active' || status == 'trialing';
  bool get inGrace => status == 'grace';

  String get statusLabel => switch (status) {
    'active' => 'فعال',
    'trialing' => 'دورهٔ آزمایشی',
    'grace' => 'مهلت تمدید',
    'expired' => 'منقضی',
    'canceled' => 'لغوشده',
    'pending_payment' => 'در انتظار پرداخت',
    _ => 'بدون اشتراک',
  };
}

/// How long the remaining allowance lasts at the pace used so far in the term.
class UsageForecast {
  const UsageForecast({
    required this.dailyHours,
    required this.daysToEmpty,
    required this.daysLeft,
  });

  static UsageForecast? between(
    UsageInfo usage,
    SubscriptionInfo subscription, {
    DateTime? now,
  }) {
    final start = subscription.periodStart;
    final end = subscription.periodEnd;
    if (start == null || end == null) return null;
    if (usage.planHours <= 0 ||
        usage.usedHours <= 0 ||
        usage.totalRemainingHours <= 0) {
      return null;
    }
    final at = now ?? DateTime.now();
    final elapsedDays = at.difference(start).inMinutes / (60 * 24);
    final leftDays = end.difference(at).inMinutes / (60 * 24);
    if (elapsedDays < 1 || leftDays <= 0) return null;
    final dailyHours = usage.usedHours / elapsedDays;
    if (dailyHours <= 0) return null;
    return UsageForecast(
      dailyHours: dailyHours,
      daysToEmpty: (usage.totalRemainingHours / dailyHours).floor(),
      daysLeft: leftDays.ceil(),
    );
  }

  final double dailyHours;
  final int daysToEmpty;
  final int daysLeft;

  /// The allowance runs out before the term does, with a day of slack for the
  /// estimate the server makes from provider tokens.
  bool get runsOutEarly => daysToEmpty < daysLeft - 1;
}

class OrderSummary {
  const OrderSummary({
    required this.id,
    required this.number,
    required this.kind,
    required this.status,
    required this.amountToman,
    this.createdAt,
    this.paidAt,
    this.invoiceId,
  });

  factory OrderSummary.fromJson(Map<String, dynamic> json) => OrderSummary(
    id: json['id'] as String,
    number: (json['number'] ?? '') as String,
    kind: (json['kind'] ?? '') as String,
    status: (json['status'] ?? '') as String,
    amountToman: (json['amount_toman'] as num?)?.toInt() ?? 0,
    createdAt: json['created_at'] is String
        ? DateTime.tryParse(json['created_at'] as String)
        : null,
    paidAt: json['paid_at'] is String
        ? DateTime.tryParse(json['paid_at'] as String)
        : null,
    invoiceId: json['invoice_id'] as String?,
  );

  final String id;
  final String number;
  final String kind;
  final String status;
  final int amountToman;
  final DateTime? createdAt;
  final DateTime? paidAt;
  final String? invoiceId;

  bool get paid => status == 'paid';
  bool get payable => status == 'draft' || status == 'pending_payment';

  String get kindLabel => switch (kind) {
    'subscription' => 'پلن ماهانه',
    'token_pack' => 'ساعت اضافه',
    _ => kind,
  };

  String get statusLabel => switch (status) {
    'draft' => 'در انتظار پرداخت',
    'pending_payment' => 'در انتظار پرداخت',
    'paid' => 'پرداخت‌شده',
    'canceled' => 'لغوشده',
    'partially_refunded' => 'بازپرداخت جزئی',
    'refunded' => 'بازپرداخت‌شده',
    _ => status,
  };
}

class OrdersPage {
  const OrdersPage({required this.total, required this.items});

  factory OrdersPage.fromJson(Map<String, dynamic> json) => OrdersPage(
    total: (json['total'] as num?)?.toInt() ?? 0,
    items: [
      for (final raw in (json['items'] as List? ?? const []))
        OrderSummary.fromJson(raw as Map<String, dynamic>),
    ],
  );

  final int total;
  final List<OrderSummary> items;
}

class OrderLine {
  const OrderLine({
    required this.kind,
    required this.description,
    required this.quantity,
    required this.unitPriceToman,
    required this.totalToman,
  });

  factory OrderLine.fromJson(Map<String, dynamic> json) => OrderLine(
    kind: (json['kind'] ?? '') as String,
    description: (json['description'] ?? '') as String,
    quantity: (json['quantity'] as num?)?.toInt() ?? 0,
    unitPriceToman: (json['unit_price_toman'] as num?)?.toInt() ?? 0,
    totalToman: (json['total_toman'] as num?)?.toInt() ?? 0,
  );

  final String kind;
  final String description;
  final int quantity;
  final int unitPriceToman;
  final int totalToman;
}

class InvoiceInfo {
  const InvoiceInfo({
    required this.id,
    required this.number,
    required this.amountToman,
    required this.netToman,
    required this.taxToman,
    required this.taxPercent,
    this.issuedAt,
  });

  factory InvoiceInfo.fromJson(Map<String, dynamic> json) => InvoiceInfo(
    id: json['id'] as String,
    number: (json['number'] ?? '') as String,
    amountToman: (json['amount_toman'] as num?)?.toInt() ?? 0,
    netToman: (json['net_toman'] as num?)?.toInt() ?? 0,
    taxToman: (json['tax_toman'] as num?)?.toInt() ?? 0,
    taxPercent: (json['tax_percent'] as num?)?.toInt() ?? 0,
    issuedAt: json['issued_at'] is String
        ? DateTime.tryParse(json['issued_at'] as String)
        : null,
  );

  final String id;
  final String number;
  final int amountToman;
  final int netToman;
  final int taxToman;
  final int taxPercent;
  final DateTime? issuedAt;
}

class PaymentInfo {
  const PaymentInfo({
    required this.gateway,
    required this.gatewayLabel,
    required this.status,
    this.refId,
    this.cardPan,
    this.failureCode,
  });

  factory PaymentInfo.fromJson(Map<String, dynamic> json) => PaymentInfo(
    gateway: (json['gateway'] ?? '') as String,
    gatewayLabel: (json['gateway_label'] ?? '') as String,
    status: (json['status'] ?? '') as String,
    refId: json['ref_id'] as String?,
    cardPan: json['card_pan'] as String?,
    failureCode: json['failure_code'] as String?,
  );

  final String gateway;
  final String gatewayLabel;
  final String status;
  final String? refId;
  final String? cardPan;
  final String? failureCode;
}

class OrderReceipt {
  const OrderReceipt({
    required this.id,
    required this.number,
    required this.kind,
    required this.status,
    required this.amountToman,
    required this.taxToman,
    required this.lines,
    this.paidAt,
    this.needsAttention = false,
    this.invoice,
    this.payment,
  });

  factory OrderReceipt.fromJson(Map<String, dynamic> json) => OrderReceipt(
    id: json['id'] as String,
    number: (json['number'] ?? '') as String,
    kind: (json['kind'] ?? '') as String,
    status: (json['status'] ?? '') as String,
    amountToman: (json['amount_toman'] as num?)?.toInt() ?? 0,
    taxToman: (json['tax_toman'] as num?)?.toInt() ?? 0,
    paidAt: json['paid_at'] is String
        ? DateTime.tryParse(json['paid_at'] as String)
        : null,
    needsAttention: json['needs_attention'] == true,
    lines: [
      for (final raw in (json['items'] as List? ?? const []))
        OrderLine.fromJson(raw as Map<String, dynamic>),
    ],
    invoice: json['invoice'] is Map
        ? InvoiceInfo.fromJson(json['invoice'] as Map<String, dynamic>)
        : null,
    payment: json['payment'] is Map
        ? PaymentInfo.fromJson(json['payment'] as Map<String, dynamic>)
        : null,
  );

  final String id;
  final String number;
  final String kind;
  final String status;
  final int amountToman;
  final int taxToman;
  final DateTime? paidAt;
  final bool needsAttention;
  final List<OrderLine> lines;
  final InvoiceInfo? invoice;
  final PaymentInfo? payment;

  bool get paid => status == 'paid';
  bool get payable => status == 'draft' || status == 'pending_payment';

  String get statusLabel => switch (status) {
    'draft' || 'pending_payment' => 'در انتظار پرداخت',
    'paid' => 'پرداخت‌شده',
    'canceled' => 'لغوشده',
    'partially_refunded' => 'بازپرداخت جزئی',
    'refunded' => 'بازپرداخت‌شده',
    _ => status,
  };

  String get kindLabel => switch (kind) {
    'subscription' => 'پلن ماهانه',
    'token_pack' => 'ساعت اضافه',
    _ => kind,
  };
}

class PaymentMethodInfo {
  const PaymentMethodInfo({
    required this.code,
    required this.name,
    required this.description,
    required this.minToman,
    required this.maxToman,
    required this.available,
    this.sandbox = false,
  });

  factory PaymentMethodInfo.fromJson(Map<String, dynamic> json) =>
      PaymentMethodInfo(
        code: json['code'] as String,
        name: (json['name'] ?? '') as String,
        description: (json['description'] ?? '') as String,
        minToman: (json['min_toman'] as num?)?.toInt() ?? 0,
        maxToman: (json['max_toman'] as num?)?.toInt() ?? 0,
        available: json['available'] == true,
        sandbox: json['sandbox'] == true,
      );

  final String code;
  final String name;
  final String description;
  final int minToman;
  final int maxToman;
  final bool available;
  final bool sandbox;
}

class UsageDay {
  const UsageDay({
    required this.day,
    required this.tokens,
    required this.hours,
  });

  factory UsageDay.fromJson(Map<String, dynamic> json) => UsageDay(
    day: json['day'] as String? ?? '',
    tokens: (json['tokens'] as num?)?.toInt() ?? 0,
    hours: _hours(json['hours']),
  );

  /// Tehran calendar day, `YYYY-MM-DD`.
  final String day;
  final int tokens;
  final double hours;

  DateTime? get date => DateTime.tryParse(day);
}

class UsageHistory {
  const UsageHistory({
    required this.days,
    required this.tokensPerHour,
    required this.totalTokens,
    required this.totalHours,
    required this.items,
  });

  factory UsageHistory.fromJson(Map<String, dynamic> json) => UsageHistory(
    days: (json['days'] as num?)?.toInt() ?? 0,
    tokensPerHour: (json['tokens_per_hour'] as num?)?.toInt() ?? 0,
    totalTokens: (json['total_tokens'] as num?)?.toInt() ?? 0,
    totalHours: _hours(json['total_hours']),
    items: [
      for (final raw in (json['items'] as List? ?? const []))
        UsageDay.fromJson(raw as Map<String, dynamic>),
    ],
  );

  final int days;
  final int tokensPerHour;
  final int totalTokens;
  final double totalHours;
  final List<UsageDay> items;

  int get peakTokens =>
      items.fold(0, (value, day) => day.tokens > value ? day.tokens : value);
}

class CreditGrantInfo {
  const CreditGrantInfo({
    required this.id,
    required this.source,
    required this.totalTokens,
    required this.remainingTokens,
    this.expiresAt,
    this.createdAt,
  });

  factory CreditGrantInfo.fromJson(Map<String, dynamic> json) =>
      CreditGrantInfo(
        id: json['id'] as String,
        source: json['source'] as String? ?? '',
        totalTokens: (json['total_tokens'] as num?)?.toInt() ?? 0,
        remainingTokens: (json['remaining_tokens'] as num?)?.toInt() ?? 0,
        expiresAt: json['expires_at'] is String
            ? DateTime.tryParse(json['expires_at'] as String)
            : null,
        createdAt: json['created_at'] is String
            ? DateTime.tryParse(json['created_at'] as String)
            : null,
      );

  final String id;
  final String source;
  final int totalTokens;
  final int remainingTokens;
  final DateTime? expiresAt;
  final DateTime? createdAt;

  double get leftFraction =>
      totalTokens <= 0 ? 0 : (remainingTokens / totalTokens).clamp(0.0, 1.0);

  String get sourceLabel => creditSourceLabel(source);
}

String creditSourceLabel(String source) => switch (source) {
  'purchase' => 'خرید ساعت اضافه',
  'reward' => 'هدیهٔ نشان',
  'invite' => 'هدیهٔ دعوت',
  'admin' => 'اعتبار دستی',
  'gift' => 'هدیه',
  'refund' => 'بازپرداخت',
  'usage' => 'مصرف',
  'expiry' => 'انقضا',
  'adjustment' => 'اصلاح',
  _ => source,
};

class CreditGrants {
  const CreditGrants({required this.totalRemainingTokens, required this.items});

  factory CreditGrants.fromJson(Map<String, dynamic> json) => CreditGrants(
    totalRemainingTokens:
        (json['total_remaining_tokens'] as num?)?.toInt() ?? 0,
    items: [
      for (final raw in (json['items'] as List? ?? const []))
        CreditGrantInfo.fromJson(raw as Map<String, dynamic>),
    ],
  );

  final int totalRemainingTokens;
  final List<CreditGrantInfo> items;
}

class CreditLedgerEntry {
  const CreditLedgerEntry({
    required this.id,
    required this.deltaTokens,
    required this.balanceAfter,
    required this.source,
    required this.description,
    this.createdAt,
  });

  factory CreditLedgerEntry.fromJson(Map<String, dynamic> json) =>
      CreditLedgerEntry(
        id: json['id'] as String,
        deltaTokens: (json['delta_tokens'] as num?)?.toInt() ?? 0,
        balanceAfter: (json['balance_after'] as num?)?.toInt() ?? 0,
        source: json['source'] as String? ?? '',
        description: json['description'] as String? ?? '',
        createdAt: json['created_at'] is String
            ? DateTime.tryParse(json['created_at'] as String)
            : null,
      );

  final String id;
  final int deltaTokens;
  final int balanceAfter;
  final String source;
  final String description;
  final DateTime? createdAt;

  bool get credit => deltaTokens >= 0;
  String get sourceLabel => creditSourceLabel(source);
}

class CreditLedgerPage {
  const CreditLedgerPage({
    required this.total,
    required this.balanceTokens,
    required this.items,
  });

  factory CreditLedgerPage.fromJson(Map<String, dynamic> json) =>
      CreditLedgerPage(
        total: (json['total'] as num?)?.toInt() ?? 0,
        balanceTokens: (json['balance_tokens'] as num?)?.toInt() ?? 0,
        items: [
          for (final raw in (json['items'] as List? ?? const []))
            CreditLedgerEntry.fromJson(raw as Map<String, dynamic>),
        ],
      );

  final int total;
  final int balanceTokens;
  final List<CreditLedgerEntry> items;
}

class DeviceSession {
  const DeviceSession({
    required this.id,
    required this.label,
    required this.prefix,
    required this.createdAt,
    required this.lastUsedAt,
    required this.current,
  });

  factory DeviceSession.fromJson(Map<String, dynamic> json) => DeviceSession(
    id: json['id'] as String,
    label: (json['label'] as String?)?.trim(),
    prefix: json['prefix'] as String? ?? '',
    createdAt: json['created_at'] is String
        ? DateTime.tryParse(json['created_at'] as String)
        : null,
    lastUsedAt: json['last_used_at'] is String
        ? DateTime.tryParse(json['last_used_at'] as String)
        : null,
    current: json['current'] == true,
  );

  final String id;
  final String? label;
  final String prefix;
  final DateTime? createdAt;
  final DateTime? lastUsedAt;
  final bool current;

  String get title =>
      (label == null || label!.isEmpty) ? 'دستگاه بدون نام' : label!;
}

class BadgeInfo {
  const BadgeInfo({
    required this.code,
    required this.title,
    required this.description,
    required this.current,
    required this.threshold,
    required this.earned,
    this.rewardTokens = 0,
    this.rewardSkipped = false,
    this.active = true,
  });

  factory BadgeInfo.fromJson(Map<String, dynamic> json) => BadgeInfo(
    code: json['code'] as String,
    title: json['title'] as String,
    description: json['description'] as String,
    current: (json['current'] as num?)?.toInt() ?? 0,
    threshold: (json['threshold'] as num?)?.toInt() ?? 1,
    earned: json['earned'] == true,
    rewardTokens: (json['reward_tokens'] as num?)?.toInt() ?? 0,
    rewardSkipped: json['reward_skipped'] == true,
    active: json['active'] != false,
  );

  final String code;
  final String title;
  final String description;
  final int current;
  final int threshold;
  final bool earned;
  final int rewardTokens;

  /// The badge was earned but the month's gift cap left no room for all of
  /// its tokens.
  final bool rewardSkipped;

  /// False for a badge the admin stopped offering; it stays listed only for
  /// people who already earned it.
  final bool active;
}

class ProgressInfo {
  const ProgressInfo({
    required this.xp,
    required this.level,
    required this.levelXp,
    required this.nextLevelXp,
    required this.streakWeeks,
    required this.badges,
    required this.newlyEarned,
    required this.giftLeftHours,
    required this.giftLimitHours,
  });

  factory ProgressInfo.fromJson(Map<String, dynamic> json) {
    final gift = (json['gift'] as Map?) ?? const {};
    final metrics = (json['metrics'] as Map?) ?? const {};
    return ProgressInfo(
      xp: (json['xp'] as num?)?.toInt() ?? 0,
      level: (json['level'] as num?)?.toInt() ?? 1,
      levelXp: (json['level_xp'] as num?)?.toInt() ?? 0,
      nextLevelXp: (json['next_level_xp'] as num?)?.toInt() ?? 25,
      streakWeeks: (metrics['streak_weeks'] as num?)?.toInt() ?? 0,
      badges: [
        for (final raw in (json['badges'] as List? ?? const []))
          BadgeInfo.fromJson(raw as Map<String, dynamic>),
      ],
      newlyEarned: [
        for (final raw in (json['newly_earned'] as List? ?? const []))
          (raw as Map)['title'] as String,
      ],
      giftLeftHours: _hours(gift['left_hours']),
      giftLimitHours: _hours(gift['limit_hours']),
    );
  }

  final int xp;
  final int level;
  final int levelXp;
  final int nextLevelXp;
  final int streakWeeks;
  final List<BadgeInfo> badges;

  /// Titles of badges this very request awarded (to celebrate once).
  final List<String> newlyEarned;
  final double giftLeftHours;
  final double giftLimitHours;

  double get levelFraction {
    final span = nextLevelXp - levelXp;
    return span <= 0 ? 1 : ((xp - levelXp) / span).clamp(0.0, 1.0);
  }
}

class InviteInfo {
  const InviteInfo({
    required this.code,
    required this.joined,
    required this.rewardHours,
    required this.enabled,
  });

  factory InviteInfo.fromJson(Map<String, dynamic> json) => InviteInfo(
    code: json['code'] as String,
    joined: (json['joined'] as num?)?.toInt() ?? 0,
    rewardHours: _hours(json['reward_hours']),
    enabled: json['enabled'] == true,
  );

  final String code;
  final int joined;
  final double rewardHours;
  final bool enabled;
}

typedef StoreCatalogue = ({
  Map<String, String> skuToPlan,
  Map<String, String> skuToPack,
  List<StorageOffer> storage,
  Set<String> recoverableStorageSkus,
  String payload,
});

class StorageOffer {
  const StorageOffer({
    required this.id,
    required this.name,
    required this.capacityGib,
    required this.priceToman,
    required this.termDays,
    this.sku,
  });

  factory StorageOffer.fromJson(Map<String, dynamic> json, {String? sku}) =>
      StorageOffer(
        id: json['id'] as String,
        name: json['name'] as String,
        capacityGib: (json['capacity_gib'] as num).toInt(),
        priceToman: (json['price_toman'] as num).toInt(),
        termDays: (json['term_days'] as num).toInt(),
        sku: sku,
      );

  final String id;
  final String name;
  final int capacityGib;
  final int priceToman;
  final int termDays;
  final String? sku;
}

class StorageUsageInfo {
  const StorageUsageInfo({
    required this.giftBytes,
    required this.remainingBytes,
    this.paidBytes = 0,
    this.paidUntil,
    this.pendingGiftBytes,
    this.giftEffectiveAt,
  });

  factory StorageUsageInfo.fromJson(Map<String, dynamic> json) =>
      StorageUsageInfo(
        giftBytes: (json['gift_bytes'] as num).toInt(),
        paidBytes: (json['paid_bytes'] as num?)?.toInt() ?? 0,
        remainingBytes:
            ((json['remaining_bytes'] ?? json['available_gift_bytes']) as num)
                .toInt(),
        paidUntil: DateTime.tryParse((json['paid_until'] as String?) ?? ''),
        pendingGiftBytes: (json['pending_gift_bytes'] as num?)?.toInt(),
        giftEffectiveAt: DateTime.tryParse(
          (json['gift_effective_at'] as String?) ?? '',
        ),
      );

  final int giftBytes;
  final int paidBytes;
  final int remainingBytes;
  final DateTime? paidUntil;
  final int? pendingGiftBytes;
  final DateTime? giftEffectiveAt;
}
