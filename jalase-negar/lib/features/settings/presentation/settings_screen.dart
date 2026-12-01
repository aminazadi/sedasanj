import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/providers.dart';
import '../../../core/utils/format.dart';
import '../../app_lock/presentation/app_lock_settings_card.dart';
import '../../meetings/application/meeting_providers.dart';
import '../../models/presentation/models_screen.dart' show ModelsBody;
import '../../onboarding/tour_overlay.dart';
import '../../onboarding/tour_step.dart';
import '../../auth/presentation/delete_account_screen.dart';
import '../../push/push_host.dart';
import '../../recording/application/live_engine_provider.dart';
import '../../updates/presentation/update_check_card.dart';
import '../../upload/upload_controller.dart';
import '../application/connection_controller.dart';
import '../application/org_access.dart';
import 'cpu_limit_card.dart';
import 'meeting_upload_card.dart';
import '../../../core/platform/api_client.dart';
import 'org_link_card.dart' show OrgRow, OrgTabBody;
import 'theme_mode_card.dart';

/// SedaSanj connection screen: pair with a QR code, a config file or pasted
/// config text; shows who the app is connected as.
class SettingsScreen extends ConsumerStatefulWidget {
  const SettingsScreen({super.key});

  @override
  ConsumerState<SettingsScreen> createState() => _SettingsScreenState();
}

/// Jumps to the tab a tour step's target lives on (the connection badge is
/// under "حساب", the upload switch under "ضبط و ارسال", the install status
/// under "مدل‌ها") so the tour's spotlight always lands on something visible
/// instead of a hidden tab.
class _SettingsScreenState extends ConsumerState<SettingsScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tabs = TabController(length: 4, vsync: this);

  @override
  void dispose() {
    _tabs.dispose();
    super.dispose();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    Uri? uri;
    try {
      uri = GoRouterState.of(context).uri;
    } on Object {
      uri = null;
    }
    final requested = uri?.queryParameters['tab'] == 'org'
        ? 1
        : uri == null
        ? null
        : switch (TourStep.fromUri(uri)) {
            TourStep.upload => 0,
            TourStep.connection => 1,
            TourStep.models => 2,
            _ => null,
          };
    if (requested != null && _tabs.index != requested) {
      _tabs.index = requested;
    }
  }

  @override
  Widget build(BuildContext context) {
    // The recording tab's send switch is about a personal account. In
    // organization-only mode the organization tab owns the destination switch
    // ('org' / 'local'), so this card is hidden instead of fighting it.
    final orgOnly =
        ref.watch(orgAccessProvider).value?.kind == OrgAccessKind.orgOnly;
    final recording = <Widget>[
      if (!orgOnly) ...[
        const _SendTranscriptCard(),
        const SizedBox(height: 12),
      ],
      const _SpeakerNameCard(),
      const SizedBox(height: 12),
      const CpuLimitCard(),
      const SizedBox(height: 12),
      const _SoundEventsCard(),
    ];
    final models = <Widget>[const ModelsBody()];
    final app = <Widget>[
      const UpdateCheckCard(),
      const SizedBox(height: 12),
      const PushSettingsCard(),
    ];

    Widget tab(List<Widget> children) => ListView(
      padding: EdgeInsets.fromLTRB(
        16,
        16,
        16,
        16 + MediaQuery.paddingOf(context).bottom,
      ),
      children: children,
    );

    return Column(
      children: [
        TabBar(
          controller: _tabs,
          // Four tabs no longer fit equally divided on a narrow phone
          // (the longest label got clipped); scrolling gives every label its
          // natural width instead.
          isScrollable: true,
          tabAlignment: TabAlignment.start,
          tabs: const [
            Tab(text: 'ضبط جلسات'),
            Tab(text: 'اتصال به سازمان'),
            Tab(text: 'مدل‌ها'),
            Tab(text: 'نسخه اپ'),
          ],
        ),
        Expanded(
          child: TabBarView(
            controller: _tabs,
            children: [
              tab(recording),
              const OrgTabBody(),
              tab(models),
              tab(app),
            ],
          ),
        ),
      ],
    );
  }
}

class _Row extends StatelessWidget {
  const _Row(this.label, this.value, {this.ltr = false});

  final String label;
  final String value;
  final bool ltr;

  @override
  Widget build(BuildContext context) => OrgRow(label, value, ltr: ltr);
}

class _SendTranscriptCard extends ConsumerWidget {
  const _SendTranscriptCard();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final enabled = ref.watch(sendTranscriptEnabledProvider).value ?? true;
    return MeetingUploadCard(
      enabled: enabled,
      onChanged: (value) async {
        await ref.read(sendTranscriptEnabledProvider.notifier).set(value);
        if (value) {
          final repo = await ref.read(meetingRepositoryProvider.future);
          await repo.enableSendForUnsent();
          ref.invalidate(meetingsProvider);
          ref.read(uploadQueueProvider.notifier).kick();
        }
      },
    );
  }
}

class _SpeakerNameCard extends ConsumerWidget {
  const _SpeakerNameCard();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final enabled = ref.watch(speakerIdEnabledProvider).value ?? true;
    const title = 'نوشتن نام گوینده در متن';
    return SsCard(
      title: title,
      trailing: Semantics(
        label: title,
        toggled: enabled,
        child: SsSwitch(
          value: enabled,
          onChanged: (v) => ref.read(speakerIdEnabledProvider.notifier).set(v),
        ),
      ),
      child: Text(
        'هنگام ضبط، نام هر گوینده کنار متن می‌آید. روی گوشی‌های ضعیف '
        'می‌توانید خاموشش کنید.',
        style: Theme.of(
          context,
        ).textTheme.bodySmall?.copyWith(color: SsColors.of(context).ink),
      ),
    );
  }
}

class _SoundEventsCard extends ConsumerWidget {
  const _SoundEventsCard();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final enabled = ref.watch(soundEventsEnabledProvider).value ?? true;
    const title = 'نوشتن خنده، گریه و صداهای دیگر در متن';
    return SsCard(
      title: title,
      trailing: Semantics(
        label: title,
        toggled: enabled,
        child: SsSwitch(
          value: enabled,
          onChanged: (v) =>
              ref.read(soundEventsEnabledProvider.notifier).set(v),
        ),
      ),
      child: Text(
        'هنگام ضبط، صداهایی مثل خنده، قهقهه، گریه، آه، سرفه و عطسه بین [ ] '
        'در متن می‌آیند، مثلاً [خنده]. این بخش به مدل «تشخیص صداهای انسانی» '
        'در بخش «مدل‌ها» نیاز دارد و روی گوشی‌های ضعیف می‌توانید خاموشش کنید.',
        style: Theme.of(
          context,
        ).textTheme.bodySmall?.copyWith(color: SsColors.of(context).ink),
      ),
    );
  }
}

/// The server's own message and error code when the profile fails, so the cause is visible.
String _profileErrorText(Object error) {
  if (error is ApiException) {
    final code = error.code;
    return code == null ? error.message : '${error.message} [$code]';
  }
  return 'نامشخص: $error';
}

/// Plan name and remaining minutes of a personal account.
class PersonalUsageRows extends ConsumerWidget {
  const PersonalUsageRows({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final profile = ref.watch(personalProfileProvider);
    return profile.when(
      loading: () => const _Row('ساعت باقی‌مانده', '…'),
      error: (e, _) => _Row('ساعت باقی‌مانده', _profileErrorText(e)),
      data: (p) {
        final usage = p.usage;
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (p.planName != null) _Row('پلن', p.planName!),
            _Row(
              'ساعت باقی‌مانده',
              usage == null
                  ? '${toPersianDigits('${p.remainingSeconds ~/ 60}')} دقیقه'
                  : usage.unlimited
                  ? 'نامحدود'
                  : 'حدود ${formatHours(usage.remainingHours)} ساعت',
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    onPressed: () => context.push('/plans'),
                    child: const Text('پلن و مصرف'),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: OutlinedButton(
                    onPressed: () => context.push('/progress'),
                    child: const Text('پیشرفت و دعوت'),
                  ),
                ),
              ],
            ),
          ],
        );
      },
    );
  }
}

/// The connection/account-management block that used to be the settings screen's
/// «حساب» tab. It now lives on the account hub as well, so the same content
/// appears where signed-in users expect it.
class AccountConnectionSection extends ConsumerWidget {
  const AccountConnectionSection({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final async = ref.watch(connectionControllerProvider);
    final controller = ref.read(connectionControllerProvider.notifier);
    final state = async.value;
    final connection = state?.connection;
    final busy = state?.busy ?? async.isLoading;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SsCard(
          title: 'وضعیت اتصال',
          trailing: TourTarget(
            step: TourStep.connection,
            child: SsBadge(connection == null ? 'متصل نیست' : 'متصل'),
          ),
          child: connection == null
              ? Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'در پنل صداسنج از «تنظیمات حساب ← اتصال‌ها»، '
                      'بخش «اتصال اپ جلسه‌نگار» را باز کنید '
                      'و QR یا فایل کانفیگ را اینجا وارد کنید.',
                    ),
                    const SizedBox(height: 8),
                    OutlinedButton(
                      onPressed: () => context.push('/plans'),
                      child: const Text('پلن‌ها و بسته‌های ساعت'),
                    ),
                  ],
                )
              : Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _Row('کاربر', connection.userName),
                    if (connection.personal)
                      const PersonalUsageRows()
                    else
                      _Row('سازمان', connection.tenantName),
                    _Row('سرور', connection.serverUrl, ltr: true),
                    if (connection.tokenPrefix.isNotEmpty)
                      _Row('توکن', '${connection.tokenPrefix}…', ltr: true),
                    if (connection.personal)
                      TextButton(
                        onPressed: busy
                            ? null
                            : () => Navigator.of(context).push(
                                MaterialPageRoute<void>(
                                  builder: (_) => const DeleteAccountScreen(),
                                ),
                              ),
                        child: Text(
                          'حذف حساب',
                          style: TextStyle(color: SsColors.of(context).danger),
                        ),
                      ),
                    const SizedBox(height: 12),
                    Row(
                      children: [
                        Expanded(
                          child: OutlinedButton(
                            onPressed: busy ? null : controller.recheck,
                            child: const Text('بررسی اتصال'),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: OutlinedButton(
                            onPressed: busy
                                ? null
                                : () => _confirmDisconnect(context, controller),
                            child: const Text('قطع اتصال'),
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
        ),
        const SizedBox(height: 12),
        if (state?.error != null) ...[
          const SizedBox(height: 12),
          SsCard(
            child: Text(
              state!.error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          ),
        ],
        const SizedBox(height: 12),
        const AppLockSettingsCard(),
        const SizedBox(height: 12),
        const ThemeModeCard(),
      ],
    );
  }
}

Future<void> _confirmDisconnect(
  BuildContext context,
  ConnectionController controller,
) async {
  final ok = await showDialog<bool>(
    context: context,
    builder: (ctx) => AlertDialog(
      title: const Text('قطع اتصال'),
      content: const Text(
        'توکن از این گوشی پاک می‌شود. برای ابطال کامل، دستگاه را در پنل هم حذف کنید.',
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(ctx, false),
          child: const Text('انصراف'),
        ),
        FilledButton(
          onPressed: () => Navigator.pop(ctx, true),
          child: const Text('قطع اتصال'),
        ),
      ],
    ),
  );
  if (ok == true) await controller.disconnect();
}
