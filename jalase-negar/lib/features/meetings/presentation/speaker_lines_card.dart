import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../app/theme.dart';
import '../../../app/widgets/ss_toast.dart';
import '../../../app/widgets/ss_widgets.dart';
import '../../../core/providers.dart';
import '../../../core/utils/format.dart';
import '../../people/application/people_providers.dart';
import '../application/meeting_providers.dart';
import '../data/attendee.dart';
import '../data/meeting.dart';
import '../data/speaker_edit.dart';

/// Speaker-labelled lines (`Name: text`) with a per-line speaker picker, a split
/// into two speakers and the "precise processing" action. Shown only when at
/// least one line has a speaker.
class SpeakerLinesCard extends ConsumerWidget {
  const SpeakerLinesCard({
    super.key,
    required this.meetingId,
    required this.segments,
    required this.editable,
    this.notice,
  });

  final String meetingId;
  final List<Segment> segments;
  final bool editable;
  final Widget? notice;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final lines = <int>[
      for (var i = 0; i < segments.length; i++)
        if (segments[i].text.trim().isNotEmpty) i,
    ];
    final header = SsSectionTitle(
      title: 'متن گفت‌وگو',
      trailing: editable
          ? TextButton.icon(
              onPressed: () => runPreciseWithToast(context, ref, meetingId),
              icon: const Icon(Icons.refresh, size: 18),
              label: const Text('تحلیل دوباره'),
            )
          : null,
    );
    return ListView.builder(
      padding: const EdgeInsets.only(bottom: 16),
      itemCount: lines.length + 1,
      itemBuilder: (context, index) {
        if (index == 0) {
          return Column(children: [?notice, header]);
        }
        final i = lines[index - 1];
        return Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: _Line(
            segment: segments[i],
            showDivider: index > 1,
            onTap: editable ? () => _edit(context, ref, i) : null,
          ),
        );
      },
    );
  }

  Future<void> _edit(BuildContext context, WidgetRef ref, int index) async {
    final people = ref.read(peopleProvider).value ?? const [];
    final present = {
      for (final a
          in ref.read(meetingAttendeesProvider(meetingId)).value ??
              const <Attendee>[])
        a.personId,
    };
    // Attendees first: they are the likeliest answer.
    final ordered = [
      ...people.where((p) => present.contains(p.clientId)),
      ...people.where((p) => !present.contains(p.clientId)),
    ];
    final choices = <SpeakerChoice>[
      for (final p in ordered)
        SpeakerChoice(name: p.name, personId: p.clientId),
      for (final c in speakersIn(segments))
        if (!c.isPerson) c,
    ];
    final action = await showModalBottomSheet<_EditAction>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (context) =>
          _PickerSheet(segment: segments[index], choices: choices),
    );
    if (action == null || !context.mounted) return;
    final actions = ref.read(meetingActionsProvider(meetingId));
    switch (action) {
      case _AddPerson():
        final id = await context.push<String>('/people/new?return=1');
        if (id == null || !context.mounted) return;
        try {
          final person = await (await ref.read(
            peopleRepositoryProvider.future,
          )).person(id);
          if (!context.mounted) return;
          if (person == null) throw StateError('Person not found');
          final repo = await ref.read(meetingRepositoryProvider.future);
          final latest = await repo.segments(meetingId);
          final original = segments[index];
          final matches = [
            for (var i = 0; i < latest.length; i++)
              if (latest[i].channel == original.channel &&
                  latest[i].startMs == original.startMs &&
                  latest[i].endMs == original.endMs &&
                  latest[i].text == original.text)
                i,
          ];
          if (matches.length != 1) throw StateError('Line changed');
          final result = await actions.saveSegments(
            assignSpeaker(
              latest,
              matches.single,
              SpeakerChoice(name: person.name, personId: person.clientId),
            ),
          );
          if (!result.stored) throw StateError('Line not saved');
          if (result.result == TranscriptSaveResult.savedOnDevice &&
              context.mounted) {
            SsToastHost.show(
              context,
              'تغییر روی دستگاه ذخیره شد؛ اتصال را بررسی و همگام‌سازی را دوباره امتحان کنید.',
            );
          }
        } catch (_) {
          if (context.mounted) {
            SsToastHost.show(
              context,
              'انتساب فرد انجام نشد (JN-SPK-0002)؛ دوباره گوینده را انتخاب کنید.',
            );
          }
        }
      case _Assign(:final choice, :final all):
        await actions.saveSegments(
          assignSpeaker(segments, index, choice, allWithSameLabel: all),
        );
      case _Split(:final first, :final second):
        final text = segments[index].text;
        final next = splitToTwoSpeakers(
          segments,
          index,
          offset: suggestSplitOffset(text),
          first: first,
          second: second,
        );
        if (identical(next, segments)) {
          if (context.mounted) {
            SsToastHost.show(context, 'این خط برای تقسیم خیلی کوتاه است.');
          }
          return;
        }
        await actions.saveSegments(next);
    }
  }
}

/// Runs the whole-recording speaker analysis and tells the user the result.
Future<void> runPreciseWithToast(
  BuildContext context,
  WidgetRef ref,
  String meetingId,
) async {
  SsToastHost.show(context, 'پردازش دقیق شروع شد؛ ممکن است چند دقیقه طول بکشد');
  final outcome = await ref
      .read(meetingActionsProvider(meetingId))
      .runPreciseProcessing();
  if (!context.mounted) return;
  SsToastHost.show(context, switch (outcome.status) {
    PreciseStatus.done =>
      'پردازش دقیق تمام شد؛ ${toPersianDigits('${outcome.changedLines}')} خط تغییر کرد',
    PreciseStatus.needsModels =>
      'مدل‌های «تشخیص گوینده» نصب نیستند؛ از بخش «مدل‌ها» دانلودشان کنید.',
    PreciseStatus.tooLong =>
      'برای ضبط بیش از ۴۰ دقیقه، تشخیص گوینده روی سرور را روشن کنید، اتصال را بررسی کنید و دوباره تلاش کنید.',
    PreciseStatus.busy => 'تا پایان ضبط یا ارسال جلسه، پردازش دقیق ممکن نیست.',
    PreciseStatus.failed =>
      'پردازش دقیق انجام نشد و چیزی تغییر نکرد؛ دوباره امتحان کنید.',
  });
  if (outcome.status == PreciseStatus.needsModels && context.mounted) {
    context.push('/models');
  }
}

sealed class _EditAction {
  const _EditAction();
}

class _AddPerson extends _EditAction {
  const _AddPerson();
}

class _Assign extends _EditAction {
  const _Assign(this.choice, {this.all = false});
  final SpeakerChoice? choice;
  final bool all;
}

class _Split extends _EditAction {
  const _Split(this.first, this.second);
  final SpeakerChoice first;
  final SpeakerChoice second;
}

class _Line extends StatelessWidget {
  const _Line({required this.segment, required this.showDivider, this.onTap});

  final Segment segment;
  final bool showDivider;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final low =
        !segment.speakerManual &&
        segment.speaker != null &&
        (segment.speakerConfidence ?? 100) < 60;
    final notes = [if (segment.overlap) 'هم‌زمان', if (low) 'احتمالاً اشتباه'];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (showDivider) const Divider(height: 1),
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 10),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      segment.speakerLabel ?? 'بدون گوینده',
                      style: theme.textTheme.labelLarge?.copyWith(
                        color: SsColors.of(context).primary,
                      ),
                    ),
                  ),
                  Text(formatDuration(Duration(milliseconds: segment.startMs))),
                  if (onTap != null)
                    IconButton(
                      tooltip: 'ویرایش گوینده',
                      icon: const Icon(Icons.edit_outlined, size: 18),
                      onPressed: onTap,
                    ),
                ],
              ),
              Text(segment.text, style: theme.textTheme.bodyMedium),
              if (notes.isNotEmpty)
                Text(
                  notes.join(' · '),
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: SsColors.of(context).warning,
                  ),
                ),
            ],
          ),
        ),
      ],
    );
  }
}

class _PickerSheet extends StatelessWidget {
  const _PickerSheet({required this.segment, required this.choices});

  final Segment segment;
  final List<SpeakerChoice> choices;

  @override
  Widget build(BuildContext context) {
    final current = firstSpeakerOf(segment);
    return SafeArea(
      child: ListView(
        shrinkWrap: true,
        children: [
          const ListTile(title: Text('گوینده‌ی این خط چه کسی است؟')),
          ListTile(
            leading: const Icon(Icons.person_add_alt_1),
            title: const Text('افزودن فرد جدید'),
            onTap: () => Navigator.pop(context, const _AddPerson()),
          ),
          for (final c in choices)
            ListTile(
              leading: Icon(c.isPerson ? Icons.person : Icons.person_outline),
              title: Text(c.name),
              selected: c == current,
              onTap: () => Navigator.pop(context, _Assign(c)),
              trailing: c.isUnknownLabel && c == current
                  ? TextButton(
                      onPressed: () async {
                        final name = await _askName(context);
                        if (name != null && context.mounted) {
                          Navigator.pop(
                            context,
                            _Assign(SpeakerChoice(name: name), all: true),
                          );
                        }
                      },
                      child: const Text('نام‌گذاری همه'),
                    )
                  : null,
            ),
          ListTile(
            leading: const Icon(Icons.person_off_outlined),
            title: const Text('بدون گوینده'),
            onTap: () => Navigator.pop(context, const _Assign(null)),
          ),
          const Divider(),
          ListTile(
            leading: const Icon(Icons.call_split),
            title: const Text('تقسیم بین دو گوینده'),
            subtitle: const Text('متن از وسط (نزدیک‌ترین فاصله) بریده می‌شود.'),
            enabled: segment.text.trim().length >= 2 && choices.length >= 2,
            onTap: () async {
              final pair = await _askPair(context, choices);
              if (pair != null && context.mounted) {
                Navigator.pop(context, _Split(pair.$1, pair.$2));
              }
            },
          ),
        ],
      ),
    );
  }

  Future<String?> _askName(BuildContext context) async {
    final controller = TextEditingController();
    final name = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('نام این گوینده'),
        content: TextField(
          controller: controller,
          autofocus: true,
          maxLength: 80,
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('انصراف'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, controller.text.trim()),
            child: const Text('ذخیره'),
          ),
        ],
      ),
    );
    controller.dispose();
    return name == null || name.isEmpty ? null : name;
  }

  Future<(SpeakerChoice, SpeakerChoice)?> _askPair(
    BuildContext context,
    List<SpeakerChoice> choices,
  ) {
    var first = choices.first;
    var second = choices[1];
    return showDialog<(SpeakerChoice, SpeakerChoice)>(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, setState) => AlertDialog(
          title: const Text('دو گوینده'),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              DropdownButton<SpeakerChoice>(
                isExpanded: true,
                value: first,
                items: [
                  for (final c in choices)
                    DropdownMenuItem(value: c, child: Text('اول: ${c.name}')),
                ],
                onChanged: (v) => setState(() => first = v ?? first),
              ),
              DropdownButton<SpeakerChoice>(
                isExpanded: true,
                value: second,
                items: [
                  for (final c in choices)
                    DropdownMenuItem(value: c, child: Text('دوم: ${c.name}')),
                ],
                onChanged: (v) => setState(() => second = v ?? second),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: const Text('انصراف'),
            ),
            FilledButton(
              onPressed: first == second
                  ? null
                  : () => Navigator.pop(context, (first, second)),
              child: const Text('تقسیم'),
            ),
          ],
        ),
      ),
    );
  }
}
