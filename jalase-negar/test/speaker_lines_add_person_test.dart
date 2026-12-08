import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:jalase_negar/core/providers.dart';
import 'package:jalase_negar/features/meetings/application/meeting_providers.dart';
import 'package:jalase_negar/features/meetings/data/meeting.dart';
import 'package:jalase_negar/features/meetings/data/meeting_repository.dart';
import 'package:jalase_negar/features/meetings/presentation/speaker_lines_card.dart';
import 'package:jalase_negar/features/people/application/people_providers.dart';
import 'package:jalase_negar/features/people/data/people_repository.dart';
import 'package:jalase_negar/features/people/data/person.dart';

final testSegments = [
  const Segment(
    channel: 0,
    startMs: 0,
    endMs: 1000,
    text: 'سلام',
    speaker: 'ناشناس 1',
  ),
  const Segment(
    channel: 0,
    startMs: 1000,
    endMs: 2000,
    text: 'درود',
    speaker: 'ناشناس 1',
  ),
];
final testPerson = Person(
  clientId: 'p',
  name: 'علی',
  visibility: PersonVisibility.private,
  version: 0,
  changeSeq: 0,
  mine: true,
  updatedAt: DateTime(2026),
);

class FakePeople implements PeopleRepository {
  @override
  Future<Person?> person(String id) async =>
      id == testPerson.clientId ? testPerson : null;
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class FakeMeetings implements MeetingRepository {
  @override
  Future<List<Segment>> segments(String id) async => testSegments;
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class FakeActions extends MeetingActions {
  FakeActions(super.ref, super.meetingId, this.save);
  final void Function(List<Segment>) save;
  @override
  Future<TranscriptSave> saveSegments(
    List<Segment> values, {
    bool settle = true,
  }) async {
    save(values);
    return const TranscriptSave(TranscriptSaveResult.saved);
  }
}

void main() {
  testWidgets('assigns the new person only to the selected line', (
    tester,
  ) async {
    List<Segment>? saved;
    final router = GoRouter(
      routes: [
        GoRoute(
          path: '/',
          builder: (_, _) => Scaffold(
            body: SpeakerLinesCard(
              meetingId: 'm',
              segments: testSegments,
              editable: true,
            ),
          ),
        ),
        GoRoute(
          path: '/people/new',
          builder: (context, _) => Scaffold(
            body: TextButton(
              onPressed: () => context.pop(testPerson.clientId),
              child: const Text('finish'),
            ),
          ),
        ),
      ],
    );
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          meetingRepositoryProvider.overrideWith((_) async => FakeMeetings()),
          peopleRepositoryProvider.overrideWith((_) async => FakePeople()),
          peopleProvider.overrideWith((_) async => []),
          meetingAttendeesProvider.overrideWith((_, _) async => []),
          meetingActionsProvider.overrideWith(
            (ref, id) => FakeActions(ref, id, (values) => saved = values),
          ),
        ],
        child: MaterialApp.router(routerConfig: router),
      ),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('ویرایش گوینده').first);
    await tester.pumpAndSettle();
    await tester.tap(find.text('افزودن فرد جدید'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('finish'));
    await tester.pumpAndSettle();
    expect(saved!.first.speakerPersonId, testPerson.clientId);
    expect(saved!.first.speaker, 'علی');
    expect(saved!.first.speakerManual, isTrue);
    expect(saved!.last.speaker, 'ناشناس 1');
    await tester.pumpWidget(const SizedBox.shrink());
    router.dispose();
  });
}
