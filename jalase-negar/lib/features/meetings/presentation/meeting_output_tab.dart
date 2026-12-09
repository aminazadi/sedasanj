import 'package:flutter/material.dart';

import '../../../app/widgets/brand_illustration.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_picker_sheet.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/platform/api_client.dart';
import '../../documents/presentation/documents_tab.dart';
import '../../catalog/application/catalog_providers.dart';
import '../data/meeting.dart';
import '../../settings/application/connection_controller.dart';
import 'category_document_tab.dart';
import 'minutes_tab.dart';
import '../application/meeting_providers.dart';
import 'send_meeting_action.dart';

/// «خروجی جلسه»: the server-built minutes and documents, shown only to a
/// signed-in account with usable plan hours; otherwise a locked state asking
/// to sign in or buy/upgrade a plan. If the plan check itself fails the output
/// is still shown, with the reason and a retry in a banner.
class MeetingOutputTab extends ConsumerWidget {
  const MeetingOutputTab({
    super.key,
    this.meetingId,
    this.remoteMeetingId,
    this.workspace = kWorkspacePrimary,
    this.destination,
    this.accountId,
    this.outputTypeCode = kBuiltinOutputType,
  });

  /// The local meeting id, used to send a not-yet-processed meeting to
  /// SedaSanj. Null for cloud meetings that are already on the server.
  final String? meetingId;

  /// Null while the meeting has not reached the server yet; the categories still show.
  final String? remoteMeetingId;

  /// The category chosen before recording. It decides which tab comes first:
  /// the built-in minutes keeps «صورت‌جلسه», and any other category opens a tab
  /// named after itself, holding its own document.
  final String outputTypeCode;

  /// The organization's meetings are read with its own device key; the
  /// personal plan check does not apply to them.
  final String workspace;
  final String? destination;
  final String? accountId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final connectionState = ref.watch(connectionControllerProvider);
    if (connectionState.isLoading && !connectionState.hasValue) {
      return const Center(child: SsProcessingMark(size: 30));
    }
    if (connectionState.hasError && !connectionState.hasValue) {
      return _OutputErrorState(
        message: 'وضعیت اتصال خوانده نشد؛ دوباره تلاش کنید.',
        onRefresh: () => ref.invalidate(connectionControllerProvider),
      );
    }
    final connection = connectionState.value?.connection;
    final loggedIn = connection != null && connection.personal;
    final remote = remoteMeetingId;
    final meetingAccountId = accountId;
    if (connection != null &&
        meetingAccountId != null &&
        meetingAccountId.isNotEmpty &&
        meetingAccountId != connection.accountId) {
      return _OutputErrorState(
        message:
            'این جلسه متعلق به حساب فعلی نیست؛ با حساب مربوط به جلسه وارد شوید.',
        actionLabel: 'ورود به حساب',
        onRefresh: () => context.push(
          Uri(
            path: '/login',
            queryParameters: {
              'return': GoRouterState.of(context).uri.toString(),
            },
          ).toString(),
        ),
      );
    }
    if (workspace == kWorkspaceOrg && remote != null && connection != null) {
      final credential = ref.watch(
        textSyncApiProvider((workspace, accountId ?? '', destination)),
      );
      if (credential.isLoading) {
        return const Center(child: CircularProgressIndicator());
      }
      if (credential.value == null) {
        return _OutputErrorState(
          message:
              'برای دریافت متن این جلسه باید به حساب سازمان متصل شوید؛ '
              'از «تنظیمات» اتصال سازمان را برقرار کنید.',
          actionLabel: 'اتصال به سازمان',
          onRefresh: () => ref.invalidate(
            textSyncApiProvider((workspace, accountId ?? '', destination)),
          ),
        );
      }
      return _OutputTabs(
        remoteMeetingId: remote,
        workspace: workspace,
        outputTypeCode: outputTypeCode,
      );
    }
    if (!loggedIn || remote == null) {
      // Categories are public and always listed. Only the account (sign-in, active plan)
      // and the meeting's place on the server decide what else is asked for.
      final noPlan =
          loggedIn && (ref.watch(usageProvider).value?.exhausted ?? false);
      const pending = 'این جلسه هنوز پردازش نشده است.';
      final prompt = connection == null
          ? _OutputPrompt(
              image: 'assets/images/brand/login-required.svg',
              pending: remote == null ? pending : null,
              hint: 'برای ساخت خروجی وارد حساب شوید یا به سازمان متصل شوید.',
              actionLabel: 'اتصال به صداسنج',
              onAction: () => showAccountAccessChoices(context),
            )
          : noPlan
          ? _OutputPrompt(
              image: 'assets/images/brand/plan-upgrade.svg',
              pending: remote == null ? pending : null,
              hint: 'پلن فعال ندارید.',
              actionLabel: 'خرید پلن',
              onAction: () => context.push('/plans'),
            )
          : null;
      // Same placement as the speakers empty state: the prompt sits in the middle of the tab,
      // and the category list follows it when there is one.
      return LayoutBuilder(
        builder: (context, constraints) => SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: constraints.maxHeight - 32),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                if (prompt != null)
                  prompt
                else ...[
                  const BrandIllustration(
                    'assets/images/brand/meeting-recording.svg',
                    width: 180,
                  ),
                  const SizedBox(height: 16),
                  const Text(pending, textAlign: TextAlign.center),
                  const SizedBox(height: 16),
                  FilledButton.icon(
                    icon: const Icon(Icons.cloud_upload_outlined, size: 18),
                    label: const Text('پردازش جلسه'),
                    onPressed: meetingId == null
                        ? null
                        : () => sendMeetingToSedasanj(context, ref, meetingId!),
                  ),
                ],
              ],
            ),
          ),
        ),
      );
    }

    final usage = ref.watch(usageProvider);
    return usage.when(
      loading: () => const Center(child: SsProcessingMark(size: 30)),
      // A failed plan check must not hide the minutes and documents: the
      // server has them regardless, so show them with the real reason and a
      // retry above. A revoked device is the exception: nothing can load.
      error: (error, _) {
        void retry() {
          ref
            ..invalidate(personalClientProvider)
            ..invalidate(orgClientProvider)
            ..invalidate(usageProvider);
        }

        if (error is ApiException && error.requiresReconnect) {
          return _OutputErrorState(
            message: _usageErrorMessage(error),
            onRefresh: retry,
          );
        }
        return _OutputTabs(
          remoteMeetingId: remote,
          workspace: workspace,
          outputTypeCode: outputTypeCode,
          banner: _PlanCheckBanner(
            message: _usageErrorMessage(error),
            onAction: retry,
          ),
        );
      },
      data: (info) {
        // Used-up hours never hide what already exists; they only block new
        // documents, so the tab stays and offers the plan page.
        final entitled = info.unlimited || !info.exhausted;
        return _OutputTabs(
          remoteMeetingId: remote,
          workspace: workspace,
          outputTypeCode: outputTypeCode,
          banner: entitled
              ? null
              : _PlanCheckBanner(
                  message:
                      'ساعت پلن تمام شده است؛ برای ساخت خروجی جدید پلن تهیه کنید.',
                  actionLabel: 'پلن و مصرف',
                  onAction: () => context.push('/plans'),
                ),
        );
      },
    );
  }
}

/// The first output tab and the documents tab, with an optional banner above.
///
/// The first tab is the meeting's own category: «صورت‌جلسه» for the built-in
/// minutes, and the category's name (for example «تقریر دروس حوزوی») when
/// another one was chosen before recording. The second tab is named for what it
/// holds — «سایر اسناد» — because «اسناد» next to a category tab read as if both
/// showed the same thing.
class _OutputTabs extends ConsumerWidget {
  const _OutputTabs({
    required this.remoteMeetingId,
    this.workspace = kWorkspacePrimary,
    this.outputTypeCode = kBuiltinOutputType,
    this.banner,
  });

  final String remoteMeetingId;
  final String workspace;
  final String outputTypeCode;
  final Widget? banner;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final builtin = outputTypeCode == kBuiltinOutputType;
    String? categoryTitle;
    if (!builtin) {
      for (final type
          in ref.watch(outputTypesProvider).value ?? const <OutputTypeInfo>[]) {
        if (type.code == outputTypeCode) categoryTitle = type.title;
      }
    }
    final colors = SsColors.of(context);
    return DefaultTabController(
      length: 2,
      child: Column(
        children: [
          ?banner,
          // A second-level switch, drawn as a button group so it reads as a
          // filter inside the output tab rather than another row of page tabs.
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 10, 12, 4),
            child: Container(
              padding: const EdgeInsets.all(3),
              decoration: BoxDecoration(
                color: colors.canvas,
                border: Border.all(color: colors.lineStrong),
                borderRadius: BorderRadius.circular(8),
              ),
              child: TabBar(
                tabs: [
                  Tab(
                    height: 36,
                    text: builtin
                        ? 'صورت‌جلسه'
                        : (categoryTitle ?? 'خروجی اصلی'),
                  ),
                  const Tab(height: 36, text: 'سایر اسناد'),
                ],
                indicatorSize: TabBarIndicatorSize.tab,
                indicator: BoxDecoration(
                  color: colors.selected,
                  borderRadius: BorderRadius.circular(6),
                ),
                dividerColor: Colors.transparent,
                labelColor: colors.primaryDark,
                unselectedLabelColor: colors.neutral,
                labelStyle: const TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w600,
                ),
                unselectedLabelStyle: const TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w400,
                ),
                overlayColor: const WidgetStatePropertyAll(Colors.transparent),
                splashFactory: NoSplash.splashFactory,
              ),
            ),
          ),
          Expanded(
            child: TabBarView(
              children: [
                builtin
                    ? MinutesTab(
                        remoteMeetingId: remoteMeetingId,
                        workspace: workspace,
                      )
                    : CategoryDocumentTab(
                        remoteMeetingId: remoteMeetingId,
                        outputTypeCode: outputTypeCode,
                        workspace: workspace,
                      ),
                DocumentsTab(
                  remoteMeetingId: remoteMeetingId,
                  workspace: workspace,
                  excludeOutputType: builtin ? null : outputTypeCode,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// Shown above the tabs when the plan check failed but the output is still
/// listed, with the real reason and a retry.
class _PlanCheckBanner extends StatelessWidget {
  const _PlanCheckBanner({
    required this.message,
    required this.onAction,
    this.actionLabel = 'بررسی دوباره',
  });

  final String message;
  final VoidCallback onAction;
  final String actionLabel;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      color: theme.colorScheme.errorContainer,
      child: Row(
        children: [
          Expanded(
            child: Text(
              message,
              style: theme.textTheme.bodySmall?.copyWith(
                color: theme.colorScheme.onErrorContainer,
              ),
            ),
          ),
          TextButton(onPressed: onAction, child: Text(actionLabel)),
        ],
      ),
    );
  }
}

/// Locked empty state for the output tab: an illustration of its own
/// (instead of [SsEmptyState]'s fixed one), a message and an action button.
/// Turns a usage-load failure into a message that names the real cause, so the
/// user knows whether to reconnect, retry, or wait.
String _usageErrorMessage(Object error) {
  if (error is ApiException) {
    if (error.requiresReconnect) {
      return 'نشست این دستگاه معتبر نیست؛ از تنظیمات دوباره وارد حساب شوید. (${error.code ?? 'token_revoked'})';
    }
    final status = error.statusCode == null
        ? ''
        : ' (HTTP ${error.statusCode})';
    return 'بررسی پلن ناموفق بود$status: ${error.message}';
  }
  return 'بررسی پلن ناموفق بود؛ پاسخ سرور خوانده نشد. دوباره تلاش کنید. (usage_unknown_error)';
}

class _OutputErrorState extends StatelessWidget {
  const _OutputErrorState({
    required this.message,
    required this.onRefresh,
    this.actionLabel = 'بررسی دوباره',
  });

  final String message;
  final VoidCallback onRefresh;
  final String actionLabel;

  @override
  Widget build(BuildContext context) => Center(
    child: Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(message, textAlign: TextAlign.center),
          const SizedBox(height: 12),
          OutlinedButton(onPressed: onRefresh, child: Text(actionLabel)),
        ],
      ),
    ),
  );
}

/// Opens the list of categories the admin published, in a drawer. Shown to everyone: no
/// account or plan is needed to see what an output can be.
class _CategoriesButton extends ConsumerWidget {
  const _CategoriesButton();

  @override
  Widget build(BuildContext context, WidgetRef ref) => OutlinedButton.icon(
    icon: const Icon(Icons.auto_awesome_outlined, size: 18),
    label: const Text('دسته‌های خروجی'),
    onPressed: () {
      ref.invalidate(outputTypesProvider);
      showSsPickerSheet<void>(context, (_) => const _CategoriesSheet());
    },
  );
}

/// The category drawer: same shell as the session-type and attendee drawers (title, search,
/// list, one closing button).
class _CategoriesSheet extends ConsumerWidget {
  const _CategoriesSheet();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final types = ref.watch(outputTypesProvider);
    return SsPickerSheet(
      title: 'دسته‌های خروجی جلسه',
      searchHint: 'جستجوی دسته',
      bodyBuilder: (context, scroll, query) => types.when(
        loading: () => const Center(child: SsProcessingMark(size: 30)),
        error: (_, _) => Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Text(
                  'فهرست دسته‌ها بارگذاری نشد؛ اینترنت را بررسی کنید و دوباره تلاش کنید.',
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  onPressed: () => ref.invalidate(outputTypesProvider),
                  icon: const Icon(Icons.refresh, size: 18),
                  label: const Text('تلاش دوباره'),
                ),
              ],
            ),
          ),
        ),
        data: (items) {
          final shown = [
            for (final t in items)
              if (query.isEmpty ||
                  t.title.contains(query) ||
                  t.description.contains(query))
                t,
          ];
          if (shown.isEmpty) {
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Text(
                  items.isEmpty
                      ? 'هنوز دسته‌ای منتشر نشده است.'
                      : 'دسته‌ای با این نام پیدا نشد.',
                  textAlign: TextAlign.center,
                ),
              ),
            );
          }
          return ListView.builder(
            controller: scroll,
            padding: const EdgeInsets.symmetric(horizontal: 16),
            itemCount: shown.length,
            itemBuilder: (context, i) => Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: _CategoryTile(type: shown[i]),
            ),
          );
        },
      ),
      footer: SsPickerConfirm(
        label: 'بستن',
        onPressed: () => Navigator.of(context).pop(),
      ),
    );
  }
}

class _CategoryTile extends StatelessWidget {
  const _CategoryTile({required this.type});

  final OutputTypeInfo type;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = SsColors.of(context);
    return SsCard(
      padding: const EdgeInsets.all(12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 40,
            height: 40,
            decoration: BoxDecoration(
              color: colors.selected,
              borderRadius: BorderRadius.circular(8),
            ),
            child: Icon(
              Icons.description_outlined,
              size: 22,
              color: colors.primary,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(type.title, style: theme.textTheme.titleSmall),
                if (type.description.isNotEmpty) ...[
                  const SizedBox(height: 2),
                  Text(
                    type.description,
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: colors.neutral,
                    ),
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/// The same layout as the speakers empty state: an illustration, a status title, one hint and
/// one action. Shown when the account cannot create output yet.
class _OutputPrompt extends StatelessWidget {
  const _OutputPrompt({
    required this.image,
    required this.hint,
    required this.actionLabel,
    required this.onAction,
    this.pending,
  });

  final String image;

  /// The meeting's status, shown as the title when there is one.
  final String? pending;
  final String hint;
  final String actionLabel;
  final VoidCallback onAction;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          BrandIllustration(image, width: 180),
          const SizedBox(height: 16),
          Text(
            pending ?? hint,
            textAlign: TextAlign.center,
            style: theme.textTheme.titleMedium,
          ),
          if (pending != null) ...[
            const SizedBox(height: 4),
            Text(
              hint,
              textAlign: TextAlign.center,
              style: theme.textTheme.bodySmall,
            ),
          ],
          const SizedBox(height: 16),
          Wrap(
            alignment: WrapAlignment.center,
            spacing: 8,
            runSpacing: 8,
            children: [
              FilledButton.icon(
                icon: const Icon(Icons.phone_android, size: 18),
                label: Text(actionLabel),
                onPressed: onAction,
              ),
              const _CategoriesButton(),
            ],
          ),
        ],
      ),
    );
  }
}
