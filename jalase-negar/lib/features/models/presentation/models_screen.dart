import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/widgets/brand_illustration.dart';
import '../../../core/models/download_manager.dart';
import '../../../core/models/model_spec.dart';
import '../../../core/utils/format.dart';
import '../../onboarding/tour_overlay.dart';
import '../../onboarding/tour_step.dart';
import '../application/models_controller.dart';
import '../../../app/widgets/ss_widgets.dart';

class ModelsScreen extends StatelessWidget {
  const ModelsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: SsAppBar(
        title: Padding(
          padding: Navigator.canPop(context)
              ? EdgeInsets.zero
              : const EdgeInsetsDirectional.only(start: 12),
          child: const Text('مدل‌های هوش مصنوعی'),
        ),
      ),
      body: const ModelsBody(),
    );
  }
}

/// The models screen's content on its own, without a Scaffold/AppBar, so it
/// can also be embedded as a settings tab.
class ModelsBody extends ConsumerStatefulWidget {
  const ModelsBody({super.key});

  @override
  ConsumerState<ModelsBody> createState() => _ModelsBodyState();
}

class _ModelsBodyState extends ConsumerState<ModelsBody> {
  late final AppLifecycleListener listener;

  @override
  void initState() {
    super.initState();
    listener = AppLifecycleListener(onResume: _refresh);
    _refresh();
  }

  void _refresh() => ref.read(modelsControllerProvider.notifier).refresh();

  @override
  void dispose() {
    listener.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(modelsControllerProvider);
    return state.loading
        ? const Center(child: SsProcessingMark(size: 30))
        : const _InstallAllCard();
  }
}

/// The only thing on this screen: one card that downloads, installs and
/// activates everything in a single tap.
class _InstallAllCard extends ConsumerWidget {
  const _InstallAllCard();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(modelsControllerProvider);
    final controller = ref.read(modelsControllerProvider.notifier);
    final theme = Theme.of(context);
    final percent = toPersianDigits('${(state.progress * 100).floor()}');
    final failed = state.hasFailure && !state.installingAll;
    final ready = state.ready && state.installTarget == null;
    final failure =
        state.items.any((item) => item.download?.error == tinyAsrInstallFailure)
        ? !state.engineAvailable
              ? 'رونویسی آفلاین در این نسخه در دسترس نیست (JN-ASR-0003). برنامه را به‌روزرسانی کنید.'
              : tinyAsrInstallFailure
        : 'دانلود کامل نشد. اینترنت را بررسی و دوباره بزنید.';
    final asrItems = [
      for (final item in state.items)
        if (item.spec.kind == ModelKind.asr) item,
    ];

    return Align(
      alignment: Alignment.topCenter,
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 432),
          child: Padding(
            padding: const EdgeInsets.all(4),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                TourTarget(
                  step: TourStep.models,
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      ExcludeSemantics(
                        child: AspectRatio(
                          aspectRatio: 480 / 230,
                          child: BrandIllustration(
                            ready
                                ? 'assets/images/brand/model-ready.svg'
                                : state.installingAll
                                ? 'assets/images/brand/model-progress.svg'
                                : 'assets/images/brand/model-download.svg',
                            fit: BoxFit.contain,
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                      Text(
                        ready
                            ? 'تمامی موارد لازم دانلود شده‌اند'
                            : state.allInstalled
                            ? 'مدل‌ها دانلود شده‌اند'
                            : 'برای تبدیل صوت به متن به‌صورت آفلاین، مدل‌ها را دانلود کنید.',
                        textAlign: TextAlign.center,
                        style: theme.textTheme.titleLarge,
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 16),
                if (state.installingAll) ...[
                  LinearProgressIndicator(value: state.progress),
                  const SizedBox(height: 8),
                  Text(
                    '$percent٪',
                    textAlign: TextAlign.center,
                    style: theme.textTheme.labelLarge,
                  ),
                  const SizedBox(height: 8),
                  TextButton(
                    onPressed: controller.cancelAll,
                    child: const Text('توقف'),
                  ),
                ] else ...[
                  if (failed) ...[
                    Text(
                      failure,
                      textAlign: TextAlign.center,
                      style: TextStyle(color: theme.colorScheme.error),
                    ),
                    const SizedBox(height: 12),
                  ],
                  if (!ready)
                    FilledButton.icon(
                      icon: Icon(
                        state.allInstalled ? Icons.refresh : Icons.download,
                      ),
                      label: Text(
                        state.allInstalled
                            ? 'فعال‌سازی مدل‌ها'
                            : 'دانلود مدل‌ها',
                      ),
                      onPressed: () => controller.installAll(),
                    ),
                ],
                if (!state.installingAll && asrItems.isNotEmpty) ...[
                  const SizedBox(height: 24),
                  Text(
                    'مدل رونویسی فعال',
                    textAlign: TextAlign.center,
                    style: theme.textTheme.titleMedium,
                  ),
                  const SizedBox(height: 4),
                  Text(
                    'مدل انتخاب‌شده برای رونویسی زنده و آفلاین جلسات استفاده می‌شود.',
                    textAlign: TextAlign.center,
                    style: theme.textTheme.bodySmall,
                  ),
                  for (final item in asrItems)
                    ListTile(
                      enabled: !item.selected || !item.installed,
                      contentPadding: EdgeInsets.zero,
                      leading: Icon(
                        item.selected
                            ? Icons.radio_button_checked
                            : Icons.radio_button_unchecked,
                        color: item.installed
                            ? theme.colorScheme.primary
                            : theme.disabledColor,
                      ),
                      title: Text(_asrTitle(item.spec)),
                      subtitle: Text(_asrStatus(item, state)),
                      trailing: _asrAction(controller, item, state),
                      onTap: item.selected && item.installed
                          ? null
                          : item.installed
                          ? () => controller.select(item.spec.id)
                          : () => controller.installAll(packId: item.spec.id),
                    ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

const _languageNamesFa = {
  'fa': 'فارسی',
  'en': 'انگلیسی',
  'ar': 'عربی',
  'tr': 'ترکی',
  'az': 'آذری',
  'ru': 'روسی',
  'uk': 'اوکراینی',
  'uz': 'ازبکی',
  'fr': 'فرانسوی',
  'de': 'آلمانی',
  'es': 'اسپانیایی',
  'it': 'ایتالیایی',
  'pt': 'پرتغالی',
  'hi': 'هندی',
  'mr': 'مراتی',
  'ur': 'اردو',
  'id': 'اندونزیایی',
  'ms': 'مالایی',
  'zh': 'چینی',
  'km': 'خمری',
};

String _languageNameFa(String code) => _languageNamesFa[code] ?? code;

String _asrTitle(ModelSpec spec) =>
    spec.languages.map(_languageNameFa).join('، ');

String _asrStatus(ModelItemState item, ModelsState state) {
  final download = item.download;
  if (download != null &&
      download.status == DownloadStatus.downloading &&
      !state.installingAll) {
    final percent = toPersianDigits('${(download.progress * 100).floor()}');
    return 'در حال دانلود $percent٪';
  }
  if (item.installed) {
    if (!item.selected || !state.ready) return 'نصب شده';
    return item.spec.languages.length > 1
        ? 'فعال؛ زبان را از کنار انتخاب کنید'
        : 'فعال';
  }
  return 'برای دانلود و نصب ضربه بزنید';
}

Widget? _asrAction(
  ModelsController controller,
  ModelItemState item,
  ModelsState state,
) {
  if (!item.installed) {
    return IconButton(
      tooltip: 'دانلود و نصب',
      icon: const Icon(Icons.download),
      onPressed: state.installingAll
          ? null
          : () => controller.installAll(packId: item.spec.id),
    );
  }
  if (item.selected && item.spec.languages.length > 1) {
    return DropdownButton<String>(
      value: item.language ?? item.spec.defaultLanguage,
      isDense: true,
      underline: const SizedBox.shrink(),
      items: [
        for (final code in item.spec.languages)
          DropdownMenuItem(value: code, child: Text(_languageNameFa(code))),
      ],
      onChanged: state.installingAll
          ? null
          : (code) {
              if (code != null) {
                controller.selectLanguage(item.spec.id, code);
              }
            },
    );
  }
  return null;
}
