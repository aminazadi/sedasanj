import 'dart:convert';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_toast.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/connection_store.dart';
import '../../../core/platform/distribution.dart';
import '../../../core/platform/platform_config.dart';
import '../../meetings/application/meeting_providers.dart';
import '../../meetings/data/meeting.dart';
import '../application/connection_controller.dart';
import '../application/org_access.dart';
import 'qr_scan_screen.dart';
import 'server_endpoint_card.dart';

/// A label/value line of the organization cards.
class OrgRow extends StatelessWidget {
  const OrgRow(this.label, this.value, {super.key, this.ltr = false});

  final String label;
  final String value;
  final bool ltr;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 64,
            child: Text(label, style: Theme.of(context).textTheme.bodySmall),
          ),
          Expanded(
            child: Text(
              value,
              textDirection: ltr ? TextDirection.ltr : null,
              textAlign: ltr ? TextAlign.left : null,
            ),
          ),
        ],
      ),
    );
  }
}

/// Links a personal account to a SedaSanj organization and chooses where new
/// meetings go ("حساب شخصی" or the organization).
class OrgLinkCard extends ConsumerStatefulWidget {
  const OrgLinkCard({super.key});

  @override
  ConsumerState<OrgLinkCard> createState() => OrgLinkCardState();
}

class OrgLinkCardState extends ConsumerState<OrgLinkCard> {
  final _code = TextEditingController();
  bool _busy = false;

  @override
  void dispose() {
    _code.dispose();
    super.dispose();
  }

  Future<void> _link() async {
    final code = _code.text.trim();
    if (code.isEmpty || _busy) return;
    setState(() => _busy = true);
    final error = await ref
        .read(connectionControllerProvider.notifier)
        .linkOrganization(code);
    if (!mounted) return;
    setState(() => _busy = false);
    if (error == null) {
      _code.clear();
      await SsToastHost.show(context, 'به سازمان متصل شد.');
    } else {
      await SsToastHost.show(context, error);
    }
  }

  Future<void> _import() async {
    final all = await ref.read(meetingsProvider.future);
    final candidates = [
      for (final m in all)
        if (m.status == MeetingStatus.complete &&
            m.remoteMeetingId != null &&
            m.workspace == kWorkspacePrimary)
          m,
    ];
    if (!mounted) return;
    if (candidates.isEmpty) {
      await SsToastHost.show(
        context,
        'جلسهٔ تمام‌شدهٔ شخصی برای کپی وجود ندارد.',
      );
      return;
    }
    final chosen = await showDialog<List<String>>(
      context: context,
      builder: (context) => _ImportDialog(meetings: candidates),
    );
    if (chosen == null || chosen.isEmpty || !mounted) return;
    setState(() => _busy = true);
    final message = await ref
        .read(connectionControllerProvider.notifier)
        .importMeetings(chosen);
    if (!mounted) return;
    setState(() => _busy = false);
    await SsToastHost.show(context, message);
  }

  Future<void> _unlink() async {
    setState(() => _busy = true);
    await ref.read(connectionControllerProvider.notifier).unlinkOrganization();
    if (!mounted) return;
    setState(() => _busy = false);
    await SsToastHost.show(
      context,
      'اتصال به سازمان قطع شد؛ مقصد جلسه‌های ارسال‌نشده حفظ شد.',
    );
  }

  @override
  Widget build(BuildContext context) {
    final access = ref.watch(orgAccessProvider).value;
    final state = ref.watch(orgLinkProvider).value;
    final link = state?.link;
    final personalName = access?.personal?.userName ?? '';
    return SsCard(
      title: 'اتصال به سازمان صداسنج',
      child: link == null
          ? Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'کد اتصال را مدیر سازمان در پنل صداسنج می‌سازد. پس از اتصال '
                  'می‌توانید جلسه‌ها را به‌جای حساب شخصی به سازمان بفرستید.',
                ),
                const SizedBox(height: 8),
                TextField(
                  controller: _code,
                  textDirection: TextDirection.ltr,
                  decoration: const InputDecoration(labelText: 'کد اتصال'),
                  onSubmitted: (_) => _link(),
                ),
                const SizedBox(height: 8),
                FilledButton(
                  onPressed: _busy ? null : _link,
                  child: const Text('اتصال به سازمان'),
                ),
              ],
            )
          : Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                OrgRow('سازمان', link.organization),
                if (personalName.isNotEmpty) OrgRow('حساب شخصی', personalName),
                const SizedBox(height: 8),
                // An organization that was connected as a plain device pairing
                // has no link row on the server, so there is nothing to copy.
                if (!ConnectionStore.isDeviceLink(link)) ...[
                  OutlinedButton(
                    onPressed: _busy ? null : _import,
                    child: const Text('کپی جلسه‌های شخصی به سازمان'),
                  ),
                  const SizedBox(height: 8),
                ],
                OutlinedButton(
                  onPressed: _busy ? null : _unlink,
                  child: const Text('قطع اتصال از سازمان'),
                ),
              ],
            ),
    );
  }
}

/// The organization-only card: who the device is connected as, the send
/// switch ("ارسال به سازمان") and disconnecting.
class OrgOnlyCard extends ConsumerStatefulWidget {
  const OrgOnlyCard({super.key, required this.name, this.sendToOrg = false});

  final String name;
  final bool sendToOrg;

  @override
  ConsumerState<OrgOnlyCard> createState() => _OrgOnlyCardState();
}

class _OrgOnlyCardState extends ConsumerState<OrgOnlyCard> {
  bool _busy = false;

  Future<void> _disconnect() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('قطع اتصال سازمان'),
        content: const Text(
          'اتصال این دستگاه به سازمان قطع می‌شود. جلسه‌های روی گوشی حذف '
          'نمی‌شوند؛ اگر گوشی مشترک است، آن‌ها را از فهرست جلسه‌ها پاک کنید. '
          'برای اتصال دوباره به کد اتصال جدید از پنل سازمان نیاز دارید.',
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
    if (ok != true || !mounted) return;
    setState(() => _busy = true);
    await ref.read(connectionControllerProvider.notifier).disconnect();
  }

  @override
  Widget build(BuildContext context) {
    return SsCard(
      title: 'اتصال به سازمان',
      trailing: const SsBadge('متصل'),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          OrgRow('سازمان', widget.name.isEmpty ? 'سازمان' : widget.name),
          const SizedBox(height: 8),
          OutlinedButton(
            onPressed: _busy ? null : _disconnect,
            child: const Text('قطع اتصال سازمان'),
          ),
        ],
      ),
    );
  }
}

/// A stand-alone card for choosing whether new meetings go to the
/// organization, displayed separately from the connection card like the other
/// settings cards.
class OrgSendCard extends ConsumerStatefulWidget {
  const OrgSendCard({super.key});

  @override
  ConsumerState<OrgSendCard> createState() => _OrgSendCardState();
}

class _OrgSendCardState extends ConsumerState<OrgSendCard> {
  bool _busy = false;

  Future<void> _toggle(bool enabled) async {
    setState(() => _busy = true);
    await ref.read(connectionControllerProvider.notifier).setOrgSendEnabled(enabled);
    if (mounted) setState(() => _busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final access = ref.watch(orgAccessProvider).value;
    if (access == null) return const SizedBox.shrink();
    final linked = access.kind == OrgAccessKind.personalLinked;
    final orgOnly = access.kind == OrgAccessKind.orgOnly;
    if (!linked && !orgOnly) return const SizedBox.shrink();
    const title = 'ارسال جلسه‌ها به سازمان';
    final subtitle = linked
        ? 'روشن: از اشتراک سازمان کم می‌شود و مدیر سازمان آن را در '
              'پنل می‌بیند. خاموش: جلسه‌های جدید در حساب شخصی شما '
              'می‌مانند و همان‌جا ارسال می‌شوند.'
        : 'روشن: جلسه‌های بعدی پس از پایان ضبط به سازمان ارسال می‌شوند. '
              'خاموش: جلسه‌ها روی همین گوشی می‌مانند و ارسال نمی‌شوند.';
    return SsCard(
      title: title,
      trailing: Semantics(
        label: title,
        toggled: access.sendToOrg,
        child: SsSwitch(
          value: access.sendToOrg,
          onChanged: _busy ? null : _toggle,
        ),
      ),
      child: Text(
        subtitle,
        style: Theme.of(
          context,
        ).textTheme.bodySmall?.copyWith(color: SsColors.of(context).ink),
      ),
    );
  }
}

class _ImportDialog extends StatefulWidget {
  const _ImportDialog({required this.meetings});

  final List<Meeting> meetings;

  @override
  State<_ImportDialog> createState() => _ImportDialogState();
}

class _ImportDialogState extends State<_ImportDialog> {
  final _picked = <String>{};

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('کپی جلسه‌ها به سازمان'),
      content: SizedBox(
        width: double.maxFinite,
        child: ListView(
          shrinkWrap: true,
          children: [
            const Text(
              'اصل جلسه در حساب شخصی می‌ماند. جلسه‌ای که روی سرور پاک شده کپی نمی‌شود.',
            ),
            for (final m in widget.meetings)
              CheckboxListTile(
                value: _picked.contains(m.remoteMeetingId),
                title: Text(m.title),
                onChanged: (on) => setState(() {
                  final id = m.remoteMeetingId!;
                  on == true ? _picked.add(id) : _picked.remove(id);
                }),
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
          onPressed: _picked.isEmpty
              ? null
              : () => Navigator.pop(context, _picked.toList()),
          child: const Text('کپی'),
        ),
      ],
    );
  }
}

/// The whole body of the settings' organization tab.
class OrgTabBody extends ConsumerWidget {
  const OrgTabBody({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final access = ref.watch(orgAccessProvider);
    return access.when(
      loading: () => const Center(child: SsProcessingMark(size: 30)),
      error: (e, _) => SsCard(
        child: Text(
          'وضعیت اتصال خوانده نشد؛ دوباره تلاش کنید.',
          style: TextStyle(color: Theme.of(context).colorScheme.error),
        ),
      ),
      data: (state) => ListView(
        padding: EdgeInsets.fromLTRB(
          16,
          16,
          16,
          16 + MediaQuery.paddingOf(context).bottom,
        ),
        children: [
          const ServerEndpointCard(),
          const SizedBox(height: 12),
          ...switch (state.kind) {
            OrgAccessKind.none => [
              _ConnectMethodsCard(mode: _ConnectMode.orgOnly),
              const SizedBox(height: 12),
              const _OfflineNote(),
            ],
            // No personal-account card here: the account tab already shows who is
            // signed in, and repeating it buries the organization work below it.
            OrgAccessKind.personalOnly => [
              _ConnectMethodsCard(mode: _ConnectMode.link),
              const SizedBox(height: 12),
              const _OfflineNote(),
            ],
            OrgAccessKind.personalLinked => [
              const OrgLinkCard(),
              const SizedBox(height: 12),
              const OrgSendCard(),
            ],
            OrgAccessKind.orgOnly => [
              OrgOnlyCard(name: state.orgName ?? ''),
              const SizedBox(height: 12),
              const OrgSendCard(),
            ],
          },
        ],
      ),
    );
  }
}

class _OfflineNote extends StatelessWidget {
  const _OfflineNote();

  @override
  Widget build(BuildContext context) {
    return Text(
      'ضبط و رونویسی روی گوشی بدون اتصال هم کار می‌کند؛ اتصال فقط برای ارسال '
      'و ساخت صورت‌جلسه در پنل است.',
      style: Theme.of(
        context,
      ).textTheme.bodySmall?.copyWith(color: SsColors.of(context).ink),
    );
  }
}

enum _ConnectMode {
  /// No account at all: the code is the organization's device pairing code.
  orgOnly,

  /// Signed in: the code links the personal account to the organization.
  link,
}

/// The three ways to connect: QR scan, config file, typed code.
class _ConnectMethodsCard extends ConsumerStatefulWidget {
  const _ConnectMethodsCard({required this.mode});

  final _ConnectMode mode;

  @override
  ConsumerState<_ConnectMethodsCard> createState() =>
      _ConnectMethodsCardState();
}

class _ConnectMethodsCardState extends ConsumerState<_ConnectMethodsCard> {
  final _code = TextEditingController();
  bool _busy = false;

  bool get _signedIn => widget.mode == _ConnectMode.link;

  @override
  void dispose() {
    _code.dispose();
    super.dispose();
  }

  Future<void> _scanQr() async {
    if (_busy) return;
    final raw = await Navigator.of(context).push<String>(
      MaterialPageRoute<String>(builder: (_) => const QrScanScreen()),
    );
    if (raw == null || !mounted) return;
    await _connectWithRaw(raw);
  }

  Future<void> _pickFile() async {
    if (_busy) return;
    setState(() => _busy = true);
    try {
      // file_picker 13 dropped `FilePicker.platform`, `withData` and the
      // FilePickerResult wrapper: one file comes back directly, and its
      // bytes are read through the PlatformFile itself.
      final picked = await FilePicker.pickFile(
        type: FileType.custom,
        allowedExtensions: const ['json', 'txt', 'conf'],
      );
      if (picked == null) return;
      final bytes = await picked.readAsBytes();
      await _connectWithRaw(utf8.decode(bytes, allowMalformed: true));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _connectWithRaw(String raw) async {
    if (_signedIn) {
      await _linkFromRaw(raw);
      return;
    }
    setState(() => _busy = true);
    await ref.read(connectionControllerProvider.notifier).connectFromText(raw);
    if (!mounted) return;
    setState(() => _busy = false);
    final error = ref.read(connectionControllerProvider).value?.error;
    await SsToastHost.show(
      context,
      error ?? 'به سازمان متصل شد؛ جلسه‌های بعدی ارسال می‌شوند.',
    );
  }

  /// In state 2 the payload only supplies the pairing code; the link is made
  /// with the personal account's own key, so the server domain must match.
  Future<void> _linkFromRaw(String raw) async {
    final connection = ref.read(connectionControllerProvider).value?.connection;
    setState(() => _busy = true);
    try {
      late final PairingPayload payload;
      try {
        payload = parsePairingPayload(jsonDecode(raw.trim()));
      } on Object {
        await SsToastHost.show(
          context,
          'متن واردشده کد اتصال جلسه‌نگار نیست؛ QR یا فایل را از پنل دوباره بگیرید.',
        );
        return;
      }
      if (connection != null && payload.serverUrl != connection.serverUrl) {
        if (!mounted) return;
        await SsToastHost.show(
          context,
          'این کد برای سرور دیگری است؛ از پنل همین سرور کد جدید بگیرید.',
        );
        return;
      }
      final error = await ref
          .read(connectionControllerProvider.notifier)
          .linkOrganization(payload.pairingCode);
      if (!mounted) return;
      await SsToastHost.show(context, error ?? 'به سازمان متصل شد.');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _connectWithCode() async {
    final code = _code.text.trim();
    if (code.isEmpty || _busy) return;
    setState(() => _busy = true);
    final notifier = ref.read(connectionControllerProvider.notifier);
    final String? error;
    if (_signedIn) {
      error = await notifier.linkOrganization(code);
    } else {
      error = await notifier.connectOrganizationOnly(pairingCode: code);
    }
    if (!mounted) return;
    setState(() => _busy = false);
    if (error == null) _code.clear();
    await SsToastHost.show(
      context,
      error ?? 'به سازمان متصل شد؛ جلسه‌های بعدی ارسال می‌شوند.',
    );
  }

  @override
  Widget build(BuildContext context) {
    final canScan = qrScanSupported;
    return SsCard(
      title: 'اتصال به سازمان',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            _signedIn
                ? 'کد اتصال را مدیر سازمان در پنل صداسنج می‌سازد؛ QR یا فایل '
                      'کانفیگ همان کد را دارد.'
                : 'کد اتصال را مدیر سازمان در پنل صداسنج می‌سازد. بدون وارد '
                      'شدن به حساب شخصی هم می‌توانید با QR، فایل کانفیگ یا کد '
                      'به سازمان وصل شوید.',
          ),
          const SizedBox(height: 10),
          if (canScan) ...[
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _busy ? null : _scanQr,
                    icon: const Icon(Icons.qr_code_scanner),
                    label: const Text('اسکن QR'),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _busy ? null : _pickFile,
                    icon: const Icon(Icons.upload_file_outlined),
                    label: const Text('فایل کانفیگ'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
          ] else
            OutlinedButton.icon(
              onPressed: _busy ? null : _pickFile,
              icon: const Icon(Icons.upload_file_outlined),
              label: const Text('انتخاب فایل کانفیگ'),
            ),
          const Divider(height: 24),
          TextField(
            controller: _code,
            textDirection: TextDirection.ltr,
            textInputAction: TextInputAction.done,
            decoration: const InputDecoration(labelText: 'کد اتصال'),
            onSubmitted: (_) => _connectWithCode(),
          ),
          const SizedBox(height: 8),
          FilledButton(
            onPressed: _busy ? null : _connectWithCode,
            child: const Text('اتصال به سازمان'),
          ),
        ],
      ),
    );
  }
}
