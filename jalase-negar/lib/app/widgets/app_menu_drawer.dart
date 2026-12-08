import 'package:flutter/material.dart';

import '../theme.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../app/theme_mode_controller.dart';
import '../../features/settings/application/connection_controller.dart'
    show
        appVersionProvider,
        connectionControllerProvider,
        personalClientProvider;
import "../../core/utils/format.dart";
import "../../features/plans/data/billing_models.dart";
import 'brand_logo.dart';
import 'theme_reveal.dart';

final _storageProvider = FutureProvider.autoDispose<StorageUsageInfo>((
  ref,
) async {
  final client = await ref.watch(personalClientProvider.future);
  return client.storageUsage().timeout(const Duration(seconds: 20));
});

/// Colours and metrics copied from the web panel's sidebar so the app drawer
/// and the admin navigation read as the same product.
const _cream = SsBrand.cream;
const _groupTan = SsBrand.paleRose;
const _activeBar = SsBrand.highlight;
const _hairline = Color(0x1AFFFFFF);

const _panelLight = LinearGradient(
  begin: Alignment.topCenter,
  end: Alignment.bottomCenter,
  colors: [SsBrand.raisedPlum, SsBrand.plum, SsBrand.deepPlum],
  stops: [0, 0.55, 1],
);

const _panelDark = LinearGradient(
  begin: Alignment.topCenter,
  end: Alignment.bottomCenter,
  colors: [Color(0xFF302337), Color(0xFF2A1F30), Color(0xFF221A28)],
  stops: [0, 0.55, 1],
);

/// Side menu reachable from the hamburger button next to the logo, and from
/// the edge-swipe gesture Scaffold already attaches to any `drawer`.
class AppMenuDrawer extends ConsumerWidget {
  const AppMenuDrawer({super.key});

  Future<void> _openWebPage(BuildContext context, Uri uri) async {
    Navigator.of(context).pop();
    try {
      await launchUrl(uri, mode: LaunchMode.externalApplication);
    } catch (_) {
      if (!context.mounted) return;
      ScaffoldMessenger.maybeOf(context)?.showSnackBar(
        SnackBar(
          content: Text(
            'باز کردن لینک ممکن نشد؛ نشانی ${uri.host} را در مرورگر باز کنید.',
          ),
        ),
      );
    }
  }

  void _go(BuildContext context, String location) {
    Navigator.of(context).pop();
    GoRouter.of(context).go(location);
  }

  void _push(BuildContext context, String location) {
    Navigator.of(context).pop();
    GoRouter.of(context).push(location);
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final dark = Theme.of(context).brightness == Brightness.dark;
    final current = GoRouterState.of(context).uri.path;
    final themeMode = ref.watch(themeModeProvider).value ?? ThemeMode.system;
    final versionAsync = ref.watch(appVersionProvider);

    return Drawer(
      backgroundColor: Colors.transparent,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadiusDirectional.only(
          topEnd: Radius.circular(8),
          bottomEnd: Radius.circular(8),
        ),
      ),
      clipBehavior: Clip.antiAlias,
      child: DecoratedBox(
        decoration: BoxDecoration(gradient: dark ? _panelDark : _panelLight),
        child: SafeArea(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Container(
                height: 96,
                alignment: Alignment.centerRight,
                decoration: const BoxDecoration(
                  border: Border(bottom: BorderSide(color: _hairline)),
                ),
                padding: const EdgeInsets.symmetric(horizontal: 20),
                child: const SsBrandLogo(
                  width: 144,
                  animated: false,
                  color: _cream,
                ),
              ),
              Expanded(
                child: SingleChildScrollView(
                  child: _DrawerMenu(
                    current: current,
                    onSelect: (entry) {
                      switch (entry.action) {
                        case _MenuAction.go:
                          _go(context, entry.route!);
                        case _MenuAction.push:
                          _push(context, entry.route!);
                        case _MenuAction.web:
                          _openWebPage(context, Uri.parse(entry.web!));
                        case _MenuAction.share:
                          Navigator.of(context).pop();
                          SharePlus.instance.share(
                            ShareParams(
                              text:
                                  'جلسه‌نگار؛ برنامه‌ای برای ضبط و پیاده‌سازی '
                                  'متن جلسات.',
                            ),
                          );
                      }
                    },
                  ),
                ),
              ),
              if (ref
                      .watch(connectionControllerProvider)
                      .value
                      ?.connection
                      ?.personal ??
                  false)
                _StorageMenu(
                  onTap: () => _push(context, '/plans?section=storage'),
                ),
              Container(
                decoration: const BoxDecoration(
                  border: Border(top: BorderSide(color: _hairline)),
                ),
                padding: const EdgeInsets.all(12),
                child: Row(
                  children: [
                    _ThemeSegmented(
                      mode: themeMode,
                      onChanged: (mode) =>
                          ref.read(themeModeProvider.notifier).setMode(mode),
                    ),
                    const Spacer(),
                    Text(
                      versionAsync.maybeWhen(
                        data: (v) => 'نسخهٔ $v',
                        orElse: () => 'نسخهٔ …',
                      ),
                      style: TextStyle(
                        fontFamily: 'YekanBakh',
                        fontSize: 12,
                        color: _cream.withValues(alpha: 0.55),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _StorageMenu extends ConsumerWidget {
  const _StorageMenu({required this.onTap});
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return ref
        .watch(_storageProvider)
        .when(
          loading: () => const Padding(
            padding: EdgeInsets.all(16),
            child: Text(
              'در حال دریافت فضای ابری',
              style: TextStyle(color: Colors.white),
            ),
          ),
          error: (_, __) => TextButton(
            onPressed: () => ref.invalidate(_storageProvider),
            child: const Text(
              'دریافت دوبارهٔ فضای ابری',
              style: TextStyle(color: Colors.white),
            ),
          ),
          data: (usage) {
            final total = usage.giftBytes + usage.paidBytes;
            final used = (total - usage.remainingBytes).clamp(0, total);
            final fraction = total > 0 ? used / total : 0.0;
            return InkWell(
              onTap: onTap,
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Text(
                          'فضای ابری',
                          style: TextStyle(color: Colors.white),
                        ),
                        Text(
                          '${toPersianDigits((fraction * 100).round().toString())}٪',
                          style: const TextStyle(color: Colors.white),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Semantics(
                      label: 'فضای مصرف‌شده',
                      value:
                          '${formatStorageAmount(used, total)} از ${formatStorageAmount(total, total)}',
                      child: LinearProgressIndicator(
                        value: fraction,
                        color: Colors.white,
                        backgroundColor: Colors.white24,
                        minHeight: 6,
                      ),
                    ),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        Expanded(
                          child: Text(
                            '${formatStorageAmount(usage.remainingBytes, total)} از ${formatStorageAmount(total, total)} باقی مانده',
                            style: const TextStyle(
                              color: Colors.white70,
                              fontSize: 12,
                            ),
                          ),
                        ),
                        const Icon(Icons.west, color: Colors.white, size: 18),
                      ],
                    ),
                    if (usage.remainingBytes == 0)
                      const Text(
                        'فضای ابری پر است.',
                        style: TextStyle(color: Colors.amber),
                      ),
                  ],
                ),
              ),
            );
          },
        );
  }
}

enum _MenuAction { go, push, web, share }

class _MenuEntry {
  const _MenuEntry(
    this.label,
    this.icon, {
    this.action = _MenuAction.go,
    this.route,
    this.web,
  });

  final String label;
  final IconData icon;
  final _MenuAction action;
  final String? route;
  final String? web;
}

class _MenuGroup {
  const _MenuGroup(this.label, this.entries);

  final String label;
  final List<_MenuEntry> entries;
}

const _menuGroups = <_MenuGroup>[
  _MenuGroup('حساب و محتوا', [
    _MenuEntry('حساب من', Icons.account_circle_outlined, route: '/account'),
    _MenuEntry(
      'کتابخانهٔ اسناد',
      Icons.folder_copy_outlined,
      action: _MenuAction.push,
      route: '/documents',
    ),
    _MenuEntry(
      'پلن و خرید ساعت',
      Icons.workspace_premium_outlined,
      action: _MenuAction.push,
      route: '/plans',
    ),
    _MenuEntry(
      'راهنما',
      Icons.help_outline,
      action: _MenuAction.push,
      route: '/guide',
    ),
  ]),
  _MenuGroup('پشتیبانی', [
    _MenuEntry(
      'درباره ما',
      Icons.info_outline,
      action: _MenuAction.web,
      web: 'https://sedasanj.ir/about',
    ),
    _MenuEntry(
      'تماس با پشتیبانی',
      Icons.support_agent_outlined,
      action: _MenuAction.web,
      web: 'https://sedasanj.ir/contact',
    ),
    _MenuEntry(
      'اشتراک‌گذاری اپ',
      Icons.share_outlined,
      action: _MenuAction.share,
    ),
  ]),
];

class _DrawerMenu extends StatefulWidget {
  const _DrawerMenu({required this.current, required this.onSelect});

  final String current;
  final ValueChanged<_MenuEntry> onSelect;

  @override
  State<_DrawerMenu> createState() => _DrawerMenuState();
}

class _DrawerMenuState extends State<_DrawerMenu> {
  static final _entries = _menuGroups
      .expand((group) => group.entries)
      .toList(growable: false);

  final _stackKey = GlobalKey();
  late final Map<String, GlobalKey> _itemKeys = {
    for (final entry in _entries) entry.label: GlobalKey(),
  };

  String? _hovered;
  Rect? _activeRect;
  Rect? _hoverRect;
  bool _measureScheduled = false;

  _MenuEntry? get _activeEntry {
    for (final entry in _entries) {
      final route = entry.route;
      if (route != null && widget.current.startsWith(route)) return entry;
    }
    return null;
  }

  @override
  void initState() {
    super.initState();
    _scheduleMeasure();
  }

  @override
  void didUpdateWidget(covariant _DrawerMenu oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.current != widget.current) _scheduleMeasure();
  }

  void _scheduleMeasure() {
    if (_measureScheduled) return;
    _measureScheduled = true;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _measureScheduled = false;
      if (mounted) _measure();
    });
  }

  Rect? _rectFor(String? label) {
    if (label == null) return null;
    final itemContext = _itemKeys[label]?.currentContext;
    final stackContext = _stackKey.currentContext;
    if (itemContext == null || stackContext == null) return null;
    final itemBox = itemContext.findRenderObject();
    final stackBox = stackContext.findRenderObject();
    if (itemBox is! RenderBox ||
        stackBox is! RenderBox ||
        !itemBox.hasSize ||
        !stackBox.hasSize) {
      return null;
    }
    final offset = itemBox.localToGlobal(Offset.zero, ancestor: stackBox);
    return offset & itemBox.size;
  }

  void _measure() {
    final activeRect = _rectFor(_activeEntry?.label);
    final hoverRect = _rectFor(_hovered);
    final activeChanged = activeRect != _activeRect;
    final hoverChanged = hoverRect != null && hoverRect != _hoverRect;
    if (!activeChanged && !hoverChanged) return;
    setState(() {
      _activeRect = activeRect;
      if (hoverRect != null) _hoverRect = hoverRect;
    });
  }

  void _setHover(String? label) {
    if (_hovered == label) return;
    final rect = _rectFor(label);
    setState(() {
      _hovered = label;
      if (rect != null) _hoverRect = rect;
    });
  }

  @override
  Widget build(BuildContext context) {
    final children = <Widget>[];
    for (var groupIndex = 0; groupIndex < _menuGroups.length; groupIndex++) {
      if (groupIndex > 0) children.add(const SizedBox(height: 4));
      final group = _menuGroups[groupIndex];
      children.add(_GroupLabel(group.label));
      for (var i = 0; i < group.entries.length; i++) {
        if (i > 0) children.add(const SizedBox(height: 2));
        final entry = group.entries[i];
        children.add(
          _DrawerItem(
            key: _itemKeys[entry.label],
            icon: entry.icon,
            label: entry.label,
            selected: _activeEntry == entry,
            hovered: _hovered == entry.label,
            onHover: () => _setHover(entry.label),
            onTap: () => widget.onSelect(entry),
          ),
        );
      }
    }

    return MouseRegion(
      onExit: (_) => _setHover(null),
      child: Padding(
        padding: const EdgeInsets.fromLTRB(12, 16, 12, 16),
        child: Stack(
          key: _stackKey,
          children: [
            if (_activeRect != null)
              AnimatedPositioned(
                key: const ValueKey('active-pill'),
                duration: const Duration(milliseconds: 380),
                curve: const Cubic(0.34, 1.3, 0.64, 1),
                left: _activeRect!.left,
                top: _activeRect!.top,
                width: _activeRect!.width,
                height: _activeRect!.height,
                child: const IgnorePointer(child: _MenuPill(active: true)),
              ),
            if (_hoverRect != null)
              AnimatedPositioned(
                key: const ValueKey('hover-pill'),
                duration: const Duration(milliseconds: 320),
                curve: const Cubic(0.34, 1.4, 0.64, 1),
                left: _hoverRect!.left,
                top: _hoverRect!.top,
                width: _hoverRect!.width,
                height: _hoverRect!.height,
                child: IgnorePointer(
                  child: AnimatedOpacity(
                    opacity: _hovered == null ? 0 : 1,
                    duration: const Duration(milliseconds: 180),
                    child: const _MenuPill(active: false),
                  ),
                ),
              ),
            Column(
              key: const ValueKey('drawer-menu-content'),
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: children,
            ),
          ],
        ),
      ),
    );
  }
}

class _MenuPill extends StatelessWidget {
  const _MenuPill({required this.active});

  final bool active;

  @override
  Widget build(BuildContext context) {
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: 1),
      duration: const Duration(milliseconds: 180),
      builder: (context, opacity, child) =>
          Opacity(opacity: opacity, child: child),
      child: Container(
        decoration: BoxDecoration(
          borderRadius: const BorderRadius.all(Radius.circular(4)),
          color: active ? Colors.white.withValues(alpha: 0.15) : null,
          gradient: active
              ? null
              : LinearGradient(
                  begin: Alignment.centerRight,
                  end: Alignment.centerLeft,
                  colors: [
                    Colors.white.withValues(alpha: 0.15),
                    Colors.white.withValues(alpha: 0.04),
                  ],
                ),
          border: active
              ? null
              : Border.all(color: Colors.white.withValues(alpha: 0.08)),
        ),
        child: Stack(
          fit: StackFit.expand,
          children: [
            Positioned(
              top: 8,
              bottom: 8,
              right: 0,
              width: 3,
              child: ColoredBox(
                color: active ? _activeBar : _activeBar.withValues(alpha: 0.55),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _GroupLabel extends StatelessWidget {
  const _GroupLabel(this.label);

  final String label;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.fromLTRB(12, 10, 12, 10),
    child: Text(
      label,
      style: TextStyle(
        fontFamily: 'YekanBakh',
        fontSize: 14,
        fontWeight: FontWeight.w600,
        color: _groupTan.withValues(alpha: 0.9),
      ),
    ),
  );
}

class _DrawerItem extends StatelessWidget {
  const _DrawerItem({
    super.key,
    required this.icon,
    required this.label,
    required this.selected,
    required this.hovered,
    required this.onHover,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final bool selected;
  final bool hovered;
  final VoidCallback onHover;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final iconColor = selected
        ? _activeBar
        : hovered
        ? Colors.white
        : _cream.withValues(alpha: 0.65);
    final textColor = selected || hovered
        ? Colors.white
        : _cream.withValues(alpha: 0.85);
    final nudge = hovered && !selected ? -3.0 : 0.0;

    return MouseRegion(
      onEnter: (_) => onHover(),
      child: GestureDetector(
        behavior: HitTestBehavior.opaque,
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
          child: TweenAnimationBuilder<double>(
            tween: Tween(end: nudge),
            duration: const Duration(milliseconds: 260),
            curve: const Cubic(0.22, 1, 0.36, 1),
            builder: (context, value, child) =>
                Transform.translate(offset: Offset(value, 0), child: child),
            child: Row(
              children: [
                TweenAnimationBuilder<Color?>(
                  tween: ColorTween(end: iconColor),
                  duration: const Duration(milliseconds: 200),
                  builder: (context, color, _) =>
                      Icon(icon, size: 20, color: color),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: AnimatedDefaultTextStyle(
                    duration: const Duration(milliseconds: 200),
                    style: TextStyle(
                      fontFamily: 'YekanBakh',
                      fontSize: 14,
                      fontWeight: selected ? FontWeight.w700 : FontWeight.w400,
                      color: textColor,
                    ),
                    child: Text(
                      label,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _ThemeSegmented extends StatelessWidget {
  const _ThemeSegmented({required this.mode, required this.onChanged});

  final ThemeMode mode;
  final ValueChanged<ThemeMode> onChanged;

  @override
  Widget build(BuildContext context) => ClipRRect(
    borderRadius: const BorderRadius.all(Radius.circular(4)),
    child: Container(
      color: Colors.black.withValues(alpha: 0.10),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          _ThemeChoice(
            mode: ThemeMode.light,
            icon: Icons.light_mode_outlined,
            label: 'روشن',
            selected: mode == ThemeMode.light,
            onChanged: onChanged,
          ),
          _ThemeChoice(
            mode: ThemeMode.dark,
            icon: Icons.dark_mode_outlined,
            label: 'تاریک',
            selected: mode == ThemeMode.dark,
            onChanged: onChanged,
          ),
          _ThemeChoice(
            mode: ThemeMode.system,
            icon: Icons.brightness_auto_outlined,
            label: 'سیستم',
            selected: mode == ThemeMode.system,
            onChanged: onChanged,
          ),
        ],
      ),
    ),
  );
}

class _ThemeChoice extends StatefulWidget {
  const _ThemeChoice({
    required this.mode,
    required this.icon,
    required this.label,
    required this.selected,
    required this.onChanged,
  });

  final ThemeMode mode;
  final IconData icon;
  final String label;
  final bool selected;
  final ValueChanged<ThemeMode> onChanged;

  @override
  State<_ThemeChoice> createState() => _ThemeChoiceState();
}

class _ThemeChoiceState extends State<_ThemeChoice> {
  bool _hovered = false;

  @override
  Widget build(BuildContext context) {
    final active = widget.selected;
    final foreground = active
        ? Colors.white
        : _hovered
        ? Colors.white
        : _cream.withValues(alpha: 0.70);
    return Tooltip(
      message: widget.label,
      child: MouseRegion(
        onEnter: (_) => setState(() => _hovered = true),
        onExit: (_) => setState(() => _hovered = false),
        child: GestureDetector(
          behavior: HitTestBehavior.opaque,
          onTap: () => ThemeReveal.revealFrom(
            context,
            () => widget.onChanged(widget.mode),
          ),
          child: AnimatedContainer(
            duration: const Duration(milliseconds: 200),
            width: 32,
            height: 32,
            alignment: Alignment.center,
            color: active
                ? Colors.white.withValues(alpha: 0.20)
                : _hovered
                ? Colors.white.withValues(alpha: 0.15)
                : Colors.transparent,
            child: Icon(widget.icon, size: 16, color: foreground),
          ),
        ),
      ),
    );
  }
}
