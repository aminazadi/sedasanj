import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/widgets/ss_toast.dart';
import '../../../core/providers.dart';
import '../../settings/application/connection_controller.dart';
import '../../settings/application/org_access.dart';
import '../../upload/upload_controller.dart';
import '../application/meeting_providers.dart';
import '../data/meeting.dart';
import 'meeting_type_picker_sheet.dart';

/// Queues a meeting's text and audio for SedaSanj now. Shared by the list tile
/// and the detail header so both behave the same. With a linked organization,
/// a meeting that was not sent yet first asks where it goes.
Future<void> sendMeetingToSedasanj(
  BuildContext context,
  WidgetRef ref,
  String meetingId,
) async {
  try {
    await _sendMeetingToSedasanj(context, ref, meetingId);
  } on Object {
    if (!context.mounted) return;
    SsToastHost.show(
      context,
      'وضعیت ارسال بررسی نشد؛ اتصال را بررسی کنید و دوباره تلاش کنید.',
    );
  }
}

Future<void> _sendMeetingToSedasanj(
  BuildContext context,
  WidgetRef ref,
  String meetingId,
) async {
  final repo = await ref.read(meetingRepositoryProvider.future);
  final meeting = await repo.byId(meetingId);
  final store = await ref.read(connectionStoreProvider.future);
  final connection = await store.load();
  if (!context.mounted) return;
  if (connection == null || await store.token() == null) {
    if (!context.mounted) return;
    await showAccountAccessChoices(context);
    return;
  }
  if (!context.mounted) return;
  if (meeting == null ||
      (meeting.accountId.isNotEmpty &&
          meeting.accountId != connection.accountId)) {
    SsToastHost.show(
      context,
      'این جلسه متعلق به حساب فعلی نیست؛ با حساب مربوط به جلسه وارد شوید.',
    );
    return;
  }
  final access = await ref.read(orgAccessProvider.future);
  final link = access.link;
  if (!context.mounted) return;
  var workspace = meeting.workspace;
  if (meeting.remoteMeetingId == null) {
    if (link != null) {
      if (!context.mounted) return;
      final chosen = await showDialog<String>(
        context: context,
        builder: (context) => SimpleDialog(
          title: const Text('این جلسه کجا ارسال شود؟'),
          children: [
            SimpleDialogOption(
              onPressed: () => Navigator.pop(context, kWorkspacePrimary),
              child: const Text('حساب شخصی'),
            ),
            SimpleDialogOption(
              onPressed: () => Navigator.pop(context, kWorkspaceOrg),
              child: Text('سازمان ${link.organization}'),
            ),
          ],
        ),
      );
      if (chosen == null) return;
      workspace = chosen;
    } else if (access.kind == OrgAccessKind.orgOnly) {
      // Organization-only device: there is one destination, so a meeting kept
      // on the phone ('local') is sent to the organization without asking.
      workspace = kWorkspaceOrg;
    } else if (workspace == kWorkspaceLocal) {
      workspace = kWorkspacePrimary;
    }
  }
  final credential = await store.workspaceCredential(connection, workspace);
  if (credential == null ||
      (workspace == kWorkspaceOrg &&
          link != null &&
          (await store.loadOrg())?.linkId != link.linkId)) {
    if (!context.mounted) return;
    SsToastHost.show(
      context,
      workspace == kWorkspaceOrg
          ? 'اتصال سازمان برقرار نیست؛ در تنظیمات دوباره به سازمان متصل شوید.'
          : 'حساب شخصی متصل نیست؛ دوباره وارد حساب شوید.',
    );
    return;
  }
  final queue = ref.read(uploadQueueProvider);
  if ((workspace == kWorkspaceOrg &&
          (connection.personal
              ? queue.orgNeedsReconnect
              : queue.needsReconnect)) ||
      (workspace == kWorkspacePrimary && queue.needsReconnect)) {
    if (!context.mounted) return;
    SsToastHost.show(
      context,
      workspace == kWorkspaceOrg
          ? 'اتصال سازمان معتبر نیست؛ در تنظیمات دوباره متصل شوید.'
          : 'نشست حساب معتبر نیست؛ دوباره وارد حساب شوید.',
    );
    return;
  }
  final current = await store.load();
  if (current == null ||
      current.accountId != connection.accountId ||
      current.serverUrl != connection.serverUrl ||
      current.personal != connection.personal) {
    if (!context.mounted) return;
    SsToastHost.show(
      context,
      'وضعیت حساب تغییر کرده است؛ دوباره برای ارسال اقدام کنید.',
    );
    return;
  }
  if (meeting.remoteMeetingId == null &&
      (meeting.error?.contains('JN-UPL-0003') ?? false)) {
    if (!context.mounted) return;
    final type = await showMeetingTypePicker(
      context,
      initial: (
        code: meeting.outputTypeCode,
        values: meeting.outputTypeInputValues,
      ),
    );
    if (type == null || !context.mounted) return;
    if (!await repo.updateUnsentOutput(meetingId, type.code, type.values)) {
      return;
    }
  }
  final queued = await ref
      .read(meetingActionsProvider(meetingId))
      .sendText(workspace: workspace, destination: credential.destination);
  if (!context.mounted) return;
  SsToastHost.show(
    context,
    queued
        ? 'جلسه در صف ارسال به صداسنج قرار گرفت'
        : 'ارسال انجام نشد؛ وضعیت اتصال و جلسه را بررسی کنید و دوباره تلاش کنید.',
  );
}

Future<void> showAccountAccessChoices(BuildContext context) async {
  final returnTo = GoRouterState.of(context).uri.toString();
  final choice = await showDialog<String>(
    context: context,
    builder: (context) => SimpleDialog(
      title: const Text('اتصال به صداسنج'),
      children: [
        const Padding(
          padding: EdgeInsets.symmetric(horizontal: 24, vertical: 8),
          child: Text('برای ادامه وارد حساب شخصی شوید یا به سازمان متصل شوید.'),
        ),
        SimpleDialogOption(
          onPressed: () => Navigator.pop(context, 'personal'),
          child: const Text('ورود به حساب شخصی'),
        ),
        SimpleDialogOption(
          onPressed: () => Navigator.pop(context, 'org'),
          child: const Text('اتصال به سازمان'),
        ),
      ],
    ),
  );
  if (!context.mounted || choice == null) return;
  if (choice == 'personal') {
    context.push(
      Uri(path: '/login', queryParameters: {'return': returnTo}).toString(),
    );
  } else {
    context.push(
      Uri(
        path: '/settings',
        queryParameters: {'tab': 'org', 'return': returnTo},
      ).toString(),
    );
  }
}
