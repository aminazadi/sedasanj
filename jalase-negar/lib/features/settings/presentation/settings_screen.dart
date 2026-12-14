import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../local_storage/local_storage_card.dart';
import '../../models/presentation/models_screen.dart' show ModelsBody;
import '../../onboarding/tour_step.dart';
import '../../push/push_host.dart';
import '../../recording/application/live_engine_provider.dart';
import '../../updates/presentation/update_check_card.dart';
import '../application/org_access.dart';
import '../application/speaker_diarization_controller.dart';
import 'cpu_limit_card.dart';
import 'server_diarization_card.dart';
import 'speaker_analysis_timing_card.dart';
import 'speaker_diarization_card.dart';
import 'meeting_upload_card.dart';
import 'org_link_card.dart' show OrgTabBody;

/// Settings: how and where meetings are recorded and sent, speaker detection,
/// the organization pairing tab, the local models and the app version. The
/// personal account lives on its own hub (`/account`), not here.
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
  late final TabController _tabs = TabController(length: 6, vsync: this);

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
    final requested = switch (uri?.queryParameters['tab']) {
      'recording' => 0,
      'speakers' => 1,
      'org' => 2,
      'models' => 3,
      'storage' => 4,
      'app' => 5,
      _ =>
        uri == null
            ? null
            : switch (TourStep.fromUri(uri)) {
                TourStep.upload => 0,
                TourStep.connection => 2,
                TourStep.models => 3,
                _ => null,
              },
    };
    if (requested != null && _tabs.index != requested) {
      _tabs.index = requested;
    }
  }

  void _saveTab(int index) {
    final router = GoRouter.maybeOf(context);
    if (router == null) return;
    final uri = GoRouterState.of(context).uri;
    final query = Map<String, String>.of(uri.queryParameters);
    final tab = [
      'recording',
      'speakers',
      'org',
      'models',
      'storage',
      'app',
    ][index];
    if (query['tab'] == tab) return;
    query['tab'] = tab;
    router.go(uri.replace(queryParameters: query).toString());
  }

  @override
  Widget build(BuildContext context) {
    ref.listen(orgAccessProvider, (previous, next) {
      final before = previous?.value?.kind;
      final after = next.value?.kind;
      if (before == null ||
          after == null ||
          before == after ||
          (after != OrgAccessKind.orgOnly &&
              after != OrgAccessKind.personalLinked)) {
        return;
      }
      final returnTo = GoRouterState.of(context).uri.queryParameters['return'];
      if (returnTo != null &&
          returnTo.startsWith('/') &&
          !returnTo.startsWith('//')) {
        context.go(returnTo);
      }
    });
    final speakerDiarization =
        ref.watch(speakerDiarizationEnabledProvider).asData?.value == true;
    final recording = <Widget>[
      const _SendTranscriptCard(),
      const SizedBox(height: 12),
      const CpuLimitCard(),
      const SizedBox(height: 12),
      const _SoundEventsCard(),
    ];
    final speakers = <Widget>[
      const SpeakerDiarizationCard(),
      if (speakerDiarization) ...[
        const SizedBox(height: 12),
        const _SpeakerNameCard(),
        const SizedBox(height: 12),
        const ServerDiarizationCard(),
        const SizedBox(height: 12),
        const SpeakerAnalysisTimingCard(),
      ],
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
          isScrollable: true,
          tabAlignment: TabAlignment.start,
          onTap: _saveTab,
          tabs: const [
            Tab(text: 'ضبط جلسات'),
            Tab(text: 'گویندگان'),
            Tab(text: 'اتصال به سازمان'),
            Tab(text: 'مدل‌ها'),
            Tab(text: 'ذخیره‌سازی'),
            Tab(text: 'نسخه اپ'),
          ],
        ),
        Expanded(
          child: NotificationListener<ScrollEndNotification>(
            onNotification: (notification) {
              if (notification.depth == 0 &&
                  notification.metrics.axis == Axis.horizontal) {
                _saveTab(_tabs.index);
              }
              return false;
            },
            child: TabBarView(
              controller: _tabs,
              children: [
                tab(recording),
                tab(speakers),
                const OrgTabBody(),
                tab(models),
                tab([
                  if (LocalStorageCard.supported)
                    const LocalStorageCard()
                  else
                    const Text(
                      'ذخیره‌سازی و پشتیبان‌گیری در این دستگاه در دسترس نیست.',
                    ),
                ]),
                tab(app),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class _SendTranscriptCard extends ConsumerWidget {
  const _SendTranscriptCard();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final enabled = ref.watch(sendTranscriptEnabledProvider).value ?? true;
    final ask = ref.watch(askSendAfterRecordingProvider).value ?? true;
    return Column(
      children: [
        MeetingUploadCard(
          enabled: enabled,
          onChanged: (value) async {
            await ref.read(sendTranscriptEnabledProvider.notifier).set(value);
          },
        ),
        const SizedBox(height: 12),
        SsCard(
          title: 'بعد از هر ضبط سؤال شود',
          trailing: Semantics(
            label: 'بعد از هر ضبط سؤال شود',
            toggled: ask,
            child: SsSwitch(
              value: ask,
              onChanged: (value) =>
                  ref.read(askSendAfterRecordingProvider.notifier).set(value),
            ),
          ),
          child: Text(
            'پس از پایان هر ضبط، برای ارسال جلسه از شما سؤال می‌شود.',
            style: Theme.of(
              context,
            ).textTheme.bodySmall?.copyWith(color: SsColors.of(context).ink),
          ),
        ),
      ],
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
