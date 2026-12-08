import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/features/meetings/application/meeting_providers.dart';
import 'package:jalase_negar/features/meetings/data/meeting.dart';
import 'package:jalase_negar/features/meetings/presentation/speaker_lines_card.dart';
import 'package:jalase_negar/features/people/application/people_providers.dart';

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
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          peopleProvider.overrideWith((_) async => []),
          meetingAttendeesProvider.overrideWith((_, _) async => []),
          meetingActionsProvider.overrideWith(
            (ref, id) => FakeActions(ref, id, (values) => saved = values),
          ),
        ],
        child: MaterialApp(
          home: Scaffold(
            body: SpeakerLinesCard(
              meetingId: 'm',
              segments: testSegments,
              editable: true,
            ),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('ویرایش گوینده').first);
    await tester.pumpAndSettle();
    await tester.tap(find.text('افزودن فرد جدید'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'علی');
    await tester.tap(find.text('ذخیره'));
    await tester.pumpAndSettle();
    expect(saved!.first.speakerPersonId, isNull);
    expect(saved!.first.speaker, 'علی');
    expect(saved!.first.speakerManual, isTrue);
    expect(saved!.last.speaker, 'ناشناس 1');
    await tester.pumpWidget(const SizedBox.shrink());
  });
}
