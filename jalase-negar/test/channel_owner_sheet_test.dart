import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/features/people/application/people_providers.dart';
import 'package:jalase_negar/features/people/data/person.dart';
import 'package:jalase_negar/features/recording/presentation/channel_owner_sheet.dart';

Person _person(String id, String name, {int voiceprints = 0}) => Person(
  clientId: id,
  name: name,
  visibility: PersonVisibility.private,
  version: 1,
  changeSeq: 1,
  mine: true,
  updatedAt: DateTime(2026, 1, 1),
  voiceprintCount: voiceprints,
);

void main() {
  final people = [
    _person('p-ali', 'علی'),
    _person('p-sara', 'سارا', voiceprints: 4),
    _person('p-reza', 'رضا', voiceprints: 2),
  ];

  testWidgets('chosen attendees lead the owner drawer in their own group', (
    tester,
  ) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [peopleProvider.overrideWith((_) async => people)],
        child: MaterialApp(
          theme: buildAppTheme(),
          home: Directionality(
            textDirection: TextDirection.rtl,
            child: Scaffold(
              body: Builder(
                builder: (context) => TextButton(
                  onPressed: () => showChannelOwnerPicker(
                    context,
                    channelLabel: 'میکروفون',
                    preferredPersonIds: const {'p-ali'},
                  ),
                  child: const Text('باز کردن'),
                ),
              ),
            ),
          ),
        ),
      ),
    );

    await tester.tap(find.text('باز کردن'));
    await tester.pumpAndSettle();

    expect(find.text('حاضران جلسه'), findsOneWidget);
    expect(find.text('سایر افراد'), findsOneWidget);
    // A preselected attendee is listed even before they have a voiceprint.
    expect(find.text('علی'), findsOneWidget);
    expect(find.text('سارا'), findsOneWidget);
    expect(find.text('رضا'), findsOneWidget);

    final ali = tester.getTopLeft(find.text('علی')).dy;
    final group = tester.getTopLeft(find.text('سایر افراد')).dy;
    final sara = tester.getTopLeft(find.text('سارا')).dy;
    expect(ali, lessThan(group));
    expect(group, lessThan(sara));
  });

  testWidgets('without preselected attendees the drawer stays one list', (
    tester,
  ) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [peopleProvider.overrideWith((_) async => people)],
        child: MaterialApp(
          theme: buildAppTheme(),
          home: Directionality(
            textDirection: TextDirection.rtl,
            child: Scaffold(
              body: Builder(
                builder: (context) => TextButton(
                  onPressed: () =>
                      showChannelOwnerPicker(context, channelLabel: 'میکروفون'),
                  child: const Text('باز کردن'),
                ),
              ),
            ),
          ),
        ),
      ),
    );

    await tester.tap(find.text('باز کردن'));
    await tester.pumpAndSettle();

    expect(find.text('حاضران جلسه'), findsNothing);
    expect(find.text('سایر افراد'), findsNothing);
    // The microphone-less people stay out of the flat list, as before.
    expect(find.text('علی'), findsNothing);
    expect(find.text('سارا'), findsOneWidget);
    expect(find.text('رضا'), findsOneWidget);
  });
}
