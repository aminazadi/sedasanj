import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../app/theme_mode_controller.dart';
import '../../features/settings/application/connection_controller.dart'
    show appVersionProvider;
import 'brand_logo.dart';
import 'theme_reveal.dart';

/// Colours copied from the web panel's sidebar so the app drawer and the admin
/// navigation read as the same product.
const _panelGreen = Color(0xFF4B6E48);
const _panelGreenDark = Color(0xFF1C2A1B);
const _cream = Color(0xFFF2F0EF);
const _tan = Color(0xFFB2AC88);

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
    final background = dark ? _panelGreenDark : _panelGreen;
    final current = GoRouterState.of(context).uri.path;
    final themeMode = ref.watch(themeModeProvider).value ?? ThemeMode.system;
    final versionAsync = ref.watch(appVersionProvider);

    return Drawer(
      backgroundColor: background,
      shape: const RoundedRectangleBorder(),
      child: ColoredBox(
        color: background,
        child: SafeArea(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Container(
                height: 96,
                alignment: Alignment.center,
                decoration: const BoxDecoration(
                  border: Border(bottom: BorderSide(color: _tan)),
                ),
                padding: const EdgeInsets.symmetric(horizontal: 20),
                child: const SsBrandLogo(
                  width: 144,
                  animated: false,
                  color: _cream,
                ),
              ),
              Expanded(
                child: ListView(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: 20,
                  ),
                  children: [
                    const _GroupLabel('حساب و محتوا'),
                    _DrawerItem(
                      icon: Icons.account_circle_outlined,
                      label: 'حساب من',
                      selected: current.startsWith('/account'),
                      onTap: () => _go(context, '/account'),
                    ),
                    _DrawerItem(
                      icon: Icons.folder_copy_outlined,
                      label: 'کتابخانهٔ اسناد',
                      selected: current.startsWith('/documents'),
                      onTap: () => _push(context, '/documents'),
                    ),
                    _DrawerItem(
                      icon: Icons.workspace_premium_outlined,
                      label: 'پلن و خرید ساعت',
                      selected: current.startsWith('/plans'),
                      onTap: () => _push(context, '/plans'),
                    ),
                    _DrawerItem(
                      icon: Icons.help_outline,
                      label: 'راهنما',
                      selected: current.startsWith('/guide'),
                      onTap: () => _push(context, '/guide'),
                    ),
                    const SizedBox(height: 20),
                    const _GroupLabel('پشتیبانی'),
                    _DrawerItem(
                      icon: Icons.info_outline,
                      label: 'درباره ما',
                      selected: false,
                      onTap: () => _openWebPage(
                        context,
                        Uri.parse('https://sedasanj.ir/about'),
                      ),
                    ),
                    _DrawerItem(
                      icon: Icons.support_agent_outlined,
                      label: 'تماس با پشتیبانی',
                      selected: false,
                      onTap: () => _openWebPage(
                        context,
                        Uri.parse('https://sedasanj.ir/contact'),
                      ),
                    ),
                    _DrawerItem(
                      icon: Icons.share_outlined,
                      label: 'اشتراک‌گذاری اپ',
                      selected: false,
                      onTap: () {
                        Navigator.of(context).pop();
                        SharePlus.instance.share(
                          ShareParams(
                            text:
                                'جلسه‌نگار؛ برنامه‌ای برای ضبط و پیاده‌سازی '
                                'متن جلسات.',
                          ),
                        );
                      },
                    ),
                  ],
                ),
              ),
              Container(
                decoration: const BoxDecoration(
                  border: Border(top: BorderSide(color: _tan)),
                ),
                padding: const EdgeInsets.fromLTRB(12, 10, 12, 10),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(
                      versionAsync.maybeWhen(
                        data: (v) => 'نسخهٔ $v',
                        orElse: () => 'نسخهٔ …',
                      ),
                      style: const TextStyle(
                        fontFamily: 'YekanBakh',
                        fontSize: 11,
                        color: _tan,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Row(
                      children: [
                        const Expanded(
                          child: Text(
                            'ظاهر برنامه',
                            style: TextStyle(
                              fontFamily: 'YekanBakh',
                              fontSize: 12,
                              color: _cream,
                            ),
                          ),
                        ),
                        _ThemeChoice(
                          mode: ThemeMode.system,
                          icon: Icons.brightness_auto_outlined,
                          selected: themeMode == ThemeMode.system,
                          onChanged: () => ref
                              .read(themeModeProvider.notifier)
                              .setMode(ThemeMode.system),
                        ),
                        _ThemeChoice(
                          mode: ThemeMode.light,
                          icon: Icons.light_mode_outlined,
                          selected: themeMode == ThemeMode.light,
                          onChanged: () => ref
                              .read(themeModeProvider.notifier)
                              .setMode(ThemeMode.light),
                        ),
                        _ThemeChoice(
                          mode: ThemeMode.dark,
                          icon: Icons.dark_mode_outlined,
                          selected: themeMode == ThemeMode.dark,
                          onChanged: () => ref
                              .read(themeModeProvider.notifier)
                              .setMode(ThemeMode.dark),
                        ),
                      ],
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

class _GroupLabel extends StatelessWidget {
  const _GroupLabel(this.label);

  final String label;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.fromLTRB(12, 0, 12, 8),
    child: Text(
      label,
      style: const TextStyle(
        fontFamily: 'YekanBakh',
        fontSize: 11,
        fontWeight: FontWeight.w500,
        color: _tan,
      ),
    ),
  );
}

class _DrawerItem extends StatefulWidget {
  const _DrawerItem({
    required this.icon,
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  State<_DrawerItem> createState() => _DrawerItemState();
}

class _DrawerItemState extends State<_DrawerItem> {
  bool _hovered = false;

  @override
  Widget build(BuildContext context) {
    final highlighted = widget.selected || _hovered;
    final iconColor = highlighted ? _panelGreen : _tan;
    final textColor = highlighted ? _panelGreen : _cream;
    return MouseRegion(
      onEnter: (_) => setState(() => _hovered = true),
      onExit: (_) => setState(() => _hovered = false),
      child: InkWell(
        onTap: widget.onTap,
        hoverColor: Colors.transparent,
        splashColor: _cream.withValues(alpha: 0.12),
        highlightColor: _cream.withValues(alpha: 0.08),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 200),
          curve: Curves.easeOut,
          color: highlighted ? _cream : Colors.transparent,
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
          child: Row(
            children: [
              Icon(widget.icon, size: 20, color: iconColor),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  widget.label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontFamily: 'YekanBakh',
                    fontSize: 14,
                    fontWeight: highlighted
                        ? FontWeight.w700
                        : FontWeight.w400,
                    color: textColor,
                  ),
                ),
              ),
              const Spacer(),
              if (widget.selected)
                Container(width: 6, height: 6, color: _panelGreen),
            ],
          ),
        ),
      ),
    );
  }
}

class _ThemeChoice extends StatelessWidget {
  const _ThemeChoice({
    required this.mode,
    required this.icon,
    required this.selected,
    required this.onChanged,
  });

  final ThemeMode mode;
  final IconData icon;
  final bool selected;
  final VoidCallback onChanged;

  @override
  Widget build(BuildContext context) => Tooltip(
    message: switch (mode) {
      ThemeMode.system => 'پیروی از گوشی',
      ThemeMode.light => 'روشن',
      ThemeMode.dark => 'تاریک',
    },
    child: Padding(
      padding: const EdgeInsets.only(left: 4),
      child: InkWell(
        onTap: () => ThemeReveal.revealFrom(context, onChanged),
        child: Container(
          width: 32,
          height: 32,
          alignment: Alignment.center,
          color: selected ? _cream : Colors.transparent,
          child: Icon(icon, size: 18, color: selected ? _panelGreen : _tan),
        ),
      ),
    ),
  );
}
