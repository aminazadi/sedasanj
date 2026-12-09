import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/app/widgets/ss_widgets.dart';
import 'package:jalase_negar/features/settings/presentation/meeting_upload_card.dart';

void main() {
  testWidgets('shows an upload switch in the section header', (tester) async {
    var enabled = true;
    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(),
        home: Scaffold(
          body: Directionality(
            textDirection: TextDirection.rtl,
            child: StatefulBuilder(
              builder: (context, setState) => MeetingUploadCard(
                enabled: enabled,
                onChanged: (value) => setState(() => enabled = value),
              ),
            ),
          ),
        ),
      ),
    );

    expect(find.byType(SsSwitch), findsOneWidget);
    expect(find.text('ارسال جلسه'), findsOneWidget);

    await tester.tap(find.byType(SsSwitch));
    await tester.pump();
    expect(enabled, isFalse);

    await tester.tap(find.byType(SsSwitch));
    await tester.pump();
    expect(enabled, isTrue);
  });
}
