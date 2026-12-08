import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/app/widgets/ss_widgets.dart';

void main() {
  testWidgets('shared app bar renders its title', (tester) async {
    await tester.pumpWidget(
      ProviderScope(
        child: MaterialApp(
          theme: buildAppTheme(),
          home: Scaffold(appBar: SsAppBar(title: const Text('جلسه‌نگار'))),
        ),
      ),
    );
    expect(find.text('جلسه‌نگار'), findsOneWidget);
  });

  testWidgets('headers keep the same RTL geometry on different pages', (
    tester,
  ) async {
    Future<List<Rect>> measure({required bool explicitLeading}) async {
      await tester.pumpWidget(
        MaterialApp(
          theme: buildAppTheme(),
          home: Directionality(
            textDirection: TextDirection.rtl,
            child: Scaffold(
              appBar: SsAppBar(
                leading: explicitLeading ? const BackButton() : null,
                title: const Text('عنوان صفحه'),
                actions: [
                  IconButton(
                    onPressed: () {},
                    icon: const Icon(Icons.help_outline),
                  ),
                ],
              ),
            ),
          ),
        ),
      );
      return [
        tester.getRect(find.byType(SsAppBar)),
        tester.getRect(find.text('عنوان صفحه')),
        tester.getRect(find.byIcon(Icons.help_outline)),
      ];
    }

    final withBack = await measure(explicitLeading: true);
    final withoutBack = await measure(explicitLeading: false);
    expect(withBack[0].height, kToolbarHeight);
    expect(withoutBack[0].height, withBack[0].height);
    expect(withoutBack[1].center.dy, withBack[1].center.dy);
    expect(withoutBack[2], withBack[2]);
  });

  testWidgets('long header titles truncate without overflowing', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(320, 640);
    addTearDown(tester.view.resetPhysicalSize);
    await tester.pumpWidget(
      MaterialApp(
        theme: buildAppTheme(),
        home: Scaffold(
          appBar: SsAppBar(
            leading: const BackButton(),
            title: const Text(
              'A very long title that must fit within the header',
            ),
            actions: [
              IconButton(onPressed: () {}, icon: const Icon(Icons.help)),
            ],
          ),
        ),
      ),
    );
    expect(tester.takeException(), isNull);
    final title = tester.widget<RichText>(
      find.descendant(
        of: find.text('A very long title that must fit within the header'),
        matching: find.byType(RichText),
      ),
    );
    expect(title.maxLines, 1);
    expect(title.overflow, TextOverflow.ellipsis);
  });

  testWidgets(
    'a lone action keeps the standard 16px gap from the screen edge, even '
    'when the screen never set actionsPadding itself',
    (tester) async {
      await tester.pumpWidget(
        ProviderScope(
          child: MaterialApp(
            theme: buildAppTheme(),
            home: Scaffold(
              appBar: SsAppBar(
                title: const Text('فرد'),
                actions: [
                  IconButton(
                    tooltip: 'تغییر نام',
                    onPressed: () {},
                    icon: const Icon(Icons.edit_outlined),
                  ),
                ],
              ),
            ),
          ),
        ),
      );
      final width =
          tester.view.physicalSize.width / tester.view.devicePixelRatio;
      expect(tester.getRect(find.byType(IconButton)).right, width - 16);
    },
  );
}
