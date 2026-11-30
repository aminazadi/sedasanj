import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/theme.dart';
import '../../people/application/people_providers.dart';
import '../../people/data/person.dart';

/// What the user chose in [showChannelOwnerPicker]: [person] null means
/// "nobody" (the voices on this microphone are recognised automatically).
class OwnerChoice {
  const OwnerChoice(this.person);
  final Person? person;
}

/// Lets the user hand a microphone to a registered person (searchable), or
/// take the assignment away. Returns null when dismissed.
///
/// [preferredPersonIds] are the people chosen as attendees before recording.
/// They get their own «حاضران جلسه» group at the top, so the owner is usually
/// one tap away instead of buried in the full list.
Future<OwnerChoice?> showChannelOwnerPicker(
  BuildContext context, {
  required String channelLabel,
  String? currentPersonId,
  Set<String> preferredPersonIds = const {},
}) => showModalBottomSheet<OwnerChoice>(
  context: context,
  showDragHandle: true,
  isScrollControlled: true,
  useSafeArea: true,
  builder: (_) => _OwnerSheet(
    channelLabel: channelLabel,
    currentPersonId: currentPersonId,
    preferredPersonIds: preferredPersonIds,
  ),
);

class _OwnerSheet extends ConsumerStatefulWidget {
  const _OwnerSheet({
    required this.channelLabel,
    this.currentPersonId,
    this.preferredPersonIds = const {},
  });

  final String channelLabel;
  final String? currentPersonId;
  final Set<String> preferredPersonIds;

  @override
  ConsumerState<_OwnerSheet> createState() => _OwnerSheetState();
}

class _OwnerSheetState extends ConsumerState<_OwnerSheet> {
  String _query = '';

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final people = ref.watch(peopleProvider);
    return DraggableScrollableSheet(
      expand: false,
      initialChildSize: 0.7,
      maxChildSize: 0.95,
      builder: (context, scroll) => Column(
        children: [
          Padding(
            padding: const EdgeInsetsDirectional.fromSTEB(16, 0, 16, 8),
            child: Align(
              alignment: AlignmentDirectional.centerStart,
              child: Text(
                'صاحب ${widget.channelLabel}',
                style: theme.textTheme.titleMedium,
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: TextField(
              onChanged: (v) => setState(() => _query = v.trim()),
              decoration: const InputDecoration(
                hintText: 'جست‌وجوی فرد',
                prefixIcon: Icon(Icons.search),
              ),
            ),
          ),
          Expanded(
            child: people.when(
              loading: () => const SizedBox.shrink(),
              error: (_, _) => const Center(
                child: Text('فهرست افراد خوانده نشد؛ دوباره باز کنید.'),
              ),
              data: (all) {
                final matched = [
                  for (final p in all)
                    if (p.name.contains(_query)) p,
                ];
                // Attendees are listed even without a voiceprint: they were
                // explicitly chosen for this meeting, and the owner label is
                // still useful. The rest of the list keeps the old rule.
                final preferred = [
                  for (final p in matched)
                    if (widget.preferredPersonIds.contains(p.clientId)) p,
                ];
                final others = [
                  for (final p in matched)
                    if (!widget.preferredPersonIds.contains(p.clientId) &&
                        p.voiceprintCount > 0)
                      p,
                ];
                final grouped = preferred.isNotEmpty;
                return ListView(
                  controller: scroll,
                  children: [
                    if (widget.currentPersonId != null)
                      ListTile(
                        leading: const Icon(Icons.person_off_outlined),
                        title: const Text('بدون صاحب (تشخیص خودکار)'),
                        onTap: () =>
                            Navigator.of(context).pop(const OwnerChoice(null)),
                      ),
                    if (grouped) _groupHeader(theme, 'حاضران جلسه'),
                    for (final p in preferred) _personTile(context, p),
                    if (grouped && others.isNotEmpty)
                      const Divider(height: 12, indent: 16, endIndent: 16),
                    if (grouped && others.isNotEmpty)
                      _groupHeader(theme, 'سایر افراد'),
                    for (final p in others) _personTile(context, p),
                    if (preferred.isEmpty && others.isEmpty)
                      const Padding(
                        padding: EdgeInsets.all(24),
                        child: Center(child: Text('فردی پیدا نشد.')),
                      ),
                  ],
                );
              },
            ),
          ),
        ],
      ),
    );
  }

  Widget _groupHeader(ThemeData theme, String label) {
    return Padding(
      padding: const EdgeInsetsDirectional.fromSTEB(16, 14, 16, 4),
      child: Text(
        label,
        style: theme.textTheme.labelLarge?.copyWith(
          color: SsColors.of(context).primary,
          fontWeight: FontWeight.w700,
        ),
      ),
    );
  }

  Widget _personTile(BuildContext context, Person person) {
    return ListTile(
      leading: Icon(
        person.clientId == widget.currentPersonId
            ? Icons.check
            : Icons.person_outline,
        color: SsColors.of(context).primary,
      ),
      title: Text(person.name),
      onTap: () => Navigator.of(context).pop(OwnerChoice(person)),
    );
  }
}
