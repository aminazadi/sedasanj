import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/app/widgets/markdown_view.dart';
import 'package:jalase_negar/features/meetings/presentation/minutes_tab.dart';

const _minutes = '''
# جلسهٔ ۹ آذر ۱۴۰۵

## خلاصه

متن **مهم** جلسه.

- اول
- دوم

1. الف
2. ب

---

> نقل قول

### موضوع یک
- نکته
''';

Future<void> _pump(WidgetTester tester, String markdown, Brightness b) async {
  await tester.pumpWidget(
    MaterialApp(
      theme: buildAppTheme(b),
      home: Directionality(
        textDirection: TextDirection.rtl,
        child: Scaffold(
          body: SingleChildScrollView(child: MarkdownView(markdown: markdown)),
        ),
      ),
    ),
  );
}

String _plainText(WidgetTester tester) => tester
    .widgetList<Text>(find.byType(Text))
    .map((t) => t.textSpan?.toPlainText() ?? t.data ?? '')
    .join('|');

void main() {
  testWidgets('the Markdown marks never reach the screen', (tester) async {
    await _pump(tester, _minutes, Brightness.light);
    final all = _plainText(tester);
    expect(all, contains('جلسهٔ ۹ آذر ۱۴۰۵'));
    expect(all, contains('متن مهم جلسه.'));
    expect(all, isNot(contains('#')));
    expect(all, isNot(contains('**')));
    expect(all, contains('•'));
    expect(all, contains('2.'));
  });

  testWidgets('the body text uses the theme ink, not a hard-coded grey', (
    tester,
  ) async {
    for (final b in [Brightness.light, Brightness.dark]) {
      await _pump(tester, _minutes, b);
      final ink = SsColors.of(tester.element(find.byType(MarkdownView))).ink;
      final colors = tester
          .widgetList<Text>(find.byType(Text))
          .where(
            (t) =>
                (t.textSpan?.toPlainText() ?? t.data ?? '') == 'متن مهم جلسه.',
          )
          .map((t) => t.textSpan?.style?.color ?? t.style?.color)
          .toList();
      expect(colors, [ink], reason: 'body text must follow $b');
    }
  });

  test('a leading # title is split into the band title and the body', () {
    final (title, body) = splitMinutesTitle(
      '\n\n# جلسهٔ ۹ آذر ۱۴۰۵\n\n## خلاصه\nمتن\n',
    );
    expect(title, 'جلسهٔ ۹ آذر ۱۴۰۵');
    expect(body, startsWith('## خلاصه'));
    expect(body, isNot(contains('# جلسهٔ')));
  });

  test('a document without a leading # keeps all its text and no title', () {
    final (title, body) = splitMinutesTitle('## خلاصه\nمتن');
    expect(title, isNull);
    expect(body, '## خلاصه\nمتن');
  });

  test('an empty # line is not a title', () {
    final (title, body) = splitMinutesTitle('#\n\nمتن');
    expect(title, isNull);
    expect(body, '#\n\nمتن');
  });

  testWidgets('the document body is selectable', (tester) async {
    await _pump(tester, _minutes, Brightness.light);
    expect(find.byType(SelectionArea), findsOneWidget);
  });
}
