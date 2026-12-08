import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/features/recording/presentation/send_recording_dialog.dart';

void main() {
  for (final send in [true, false]) {
    testWidgets('returns send=$send and the remembered choice', (tester) async {
      SendRecordingChoice? result;
      await tester.pumpWidget(
        MaterialApp(
          theme: buildAppTheme(),
          home: Builder(
            builder: (context) => Scaffold(
              body: TextButton(
                onPressed: () async {
                  result = await showDialog<SendRecordingChoice>(
                    context: context,
                    builder: (_) => const SendRecordingDialog(),
                  );
                },
                child: const Text('open'),
              ),
            ),
          ),
        ),
      );
      await tester.tap(find.text('open'));
      await tester.pumpAndSettle();
      await tester.tap(find.byType(CheckboxListTile));
      await tester.pumpAndSettle();
      await tester.tap(
        send
            ? find.text('ارسال به صداسنج').last
            : find.text('فعلاً ارسال نشود'),
      );
      await tester.pumpAndSettle();
      expect(result?.send, send);
      expect(result?.remember, isTrue);
    });
  }
}
