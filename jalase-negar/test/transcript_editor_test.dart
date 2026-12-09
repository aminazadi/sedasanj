import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/widgets/ss_toast.dart';
import 'package:jalase_negar/features/meetings/application/meeting_providers.dart';
import 'package:jalase_negar/features/meetings/presentation/transcript_editor.dart';

const _ok = TranscriptSave(TranscriptSaveResult.saved);
const _failed = TranscriptSave(TranscriptSaveResult.failed);

GlobalKey<TranscriptEditorState> _editorKey =
    GlobalKey<TranscriptEditorState>();

Widget _host({
  required String text,
  required Future<TranscriptSave> Function(String) onSave,
  bool readOnly = false,
  String? notice,
  String? noticeActionLabel,
  VoidCallback? onNoticeAction,
  VoidCallback? onOpenEditor,
}) {
  _editorKey = GlobalKey<TranscriptEditorState>();
  return MaterialApp(
    builder: (context, child) => Directionality(
      textDirection: TextDirection.rtl,
      child: SsToastHost(child: child!),
    ),
    home: Builder(
      builder: (context) => Scaffold(
        body: onOpenEditor == null
            ? Column(
                children: [
                  Expanded(
                    child: TranscriptEditor(
                      key: _editorKey,
                      savedText: text,
                      onSave: onSave,
                      readOnly: readOnly,
                      notice: notice,
                      noticeActionLabel: noticeActionLabel,
                      onNoticeAction: onNoticeAction,
                    ),
                  ),
                ],
              )
            : Center(
                child: TextButton(
                  onPressed: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => Scaffold(
                        body: Column(
                          children: [
                            Expanded(
                              child: TranscriptEditor(
                                savedText: text,
                                onSave: onSave,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                  child: const Text('open'),
                ),
              ),
      ),
    ),
  );
}

// The find bar's fields come before the main one while it is open.
Finder get _field => find.byType(TextField).last;
String get _value =>
    (find.byType(TextField).evaluate().last.widget as TextField)
        .controller!
        .text;

Future<void> _type(WidgetTester tester, String text) async {
  await tester.enterText(_field, text);
  await tester.pump();
}

Future<void> _tap(WidgetTester tester, String tooltip) async {
  await tester.tap(find.byTooltip(tooltip));
  await tester.pump();
}

bool _enabled(WidgetTester tester, String label) =>
    tester
        .widget<IconButton>(
          find
              .ancestor(
                of: find.byTooltip(label),
                matching: find.byType(IconButton),
              )
              .first,
        )
        .onPressed !=
    null;

void main() {
  testWidgets('shows the saved text and starts clean', (tester) async {
    await tester.pumpWidget(
      _host(text: 'یک\nدو', onSave: (_) async => _ok),
    );
    expect(_value, 'یک\nدو');
    expect(find.text('ذخیره شد'), findsOneWidget);
    expect(find.text('ذخیره ویرایش'), findsNothing);
  });

  testWidgets('typing is not saved until the save button is pressed', (
    tester,
  ) async {
    final saves = <String>[];
    await tester.pumpWidget(
      _host(
        text: 'یک\nدو',
        onSave: (text) async {
          saves.add(text);
          return _ok;
        },
      ),
    );
    await _type(tester, '  یک  \n\n\nدوم \n');
    expect(find.text('ذخیره ویرایش'), findsOneWidget);
    await tester.pump(const Duration(seconds: 5));
    expect(saves, isEmpty, reason: 'no timer saves the text behind the user');

    await tester.tap(find.text('ذخیره ویرایش'));
    await tester.pump();
    expect(saves, ['یک\nدوم']);
    expect(find.text('ذخیره شد'), findsOneWidget);
    expect(find.text('ذخیره ویرایش'), findsNothing);
    // The field keeps what was typed, e.g. the new line after the last one.
    expect(_value, '  یک  \n\n\nدوم \n');
    await tester.pumpWidget(const SizedBox.shrink());
  });

  testWidgets('a pause in typing does not save by itself', (tester) async {
    var saves = 0;
    await tester.pumpWidget(
      _host(
        text: 'یک',
        onSave: (_) async {
          saves++;
          return _ok;
        },
      ),
    );
    await _type(tester, 'یک ا');
    await tester.pump(const Duration(seconds: 2));
    await _type(tester, 'یک اب');
    await tester.pump(const Duration(seconds: 70));
    expect(saves, 0);
    await tester.pumpWidget(const SizedBox.shrink());
  });

  testWidgets('going to the background saves pending edits', (tester) async {
    final saves = <String>[];
    await tester.pumpWidget(
      _host(
        text: 'یک',
        onSave: (text) async {
          saves.add(text);
          return _ok;
        },
      ),
    );
    await _type(tester, 'یکی');
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
    await tester.pump();
    expect(saves, ['یکی']);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pumpWidget(const SizedBox.shrink());
  });

  testWidgets('typing during a save is kept and saved next', (tester) async {
    final first = Completer<TranscriptSave>();
    final texts = <String>[];
    await tester.pumpWidget(
      _host(
        text: 'یک',
        onSave: (text) {
          texts.add(text);
          return texts.length == 1 ? first.future : Future.value(_ok);
        },
      ),
    );
    await _type(tester, 'یکی');
    await tester.tap(find.text('ذخیره ویرایش'));
    await tester.pump();
    expect(texts, ['یکی']);

    await _type(tester, 'یکیم');
    first.complete(_ok);
    await tester.pump();
    expect(_value, 'یکیم');
    expect(find.text('ذخیره ویرایش'), findsOneWidget);
    await tester.tap(find.text('ذخیره ویرایش'));
    await tester.pump();
    expect(texts, ['یکی', 'یکیم']);
    expect(find.text('ذخیره شد'), findsOneWidget);
    await tester.pumpWidget(const SizedBox.shrink());
  });

  for (final (result, message) in [
    (TranscriptSaveResult.synced, 'ویرایش برای صداسنج ارسال شد'),
    (
      TranscriptSaveResult.savedOnDevice,
      'ویرایش روی گوشی ذخیره شد؛ ارسال به صداسنج انجام نشد',
    ),
  ]) {
    testWidgets('tells what happened to the server copy: ${result.name}', (
      tester,
    ) async {
      await tester.pumpWidget(
        _host(text: 'یک', onSave: (_) async => TranscriptSave(result)),
      );
      await _type(tester, 'یکی');
      await tester.tap(find.text('ذخیره ویرایش'));
      await tester.pump();

      expect(find.text(message), findsOneWidget);
      expect(_value, 'یکی');
      expect(find.text('ذخیره شد'), findsOneWidget);
      await tester.pumpWidget(const SizedBox.shrink());
    });
  }

  testWidgets('the notice offers its action', (tester) async {
    var taps = 0;
    await tester.pumpWidget(
      _host(
        text: 'یک',
        notice: 'هنوز نرسیده',
        noticeActionLabel: 'ارسال دوباره',
        onNoticeAction: () => taps++,
        onSave: (_) async => _ok,
      ),
    );
    await tester.tap(find.text('ارسال دوباره'));
    expect(taps, 1);
  });

  testWidgets('a failed save keeps the edits and offers a retry', (
    tester,
  ) async {
    var fail = true;
    var saves = 0;
    await tester.pumpWidget(
      _host(
        text: 'یک',
        onSave: (_) async {
          saves++;
          return fail ? _failed : _ok;
        },
      ),
    );
    await _type(tester, 'یکی');
    await tester.tap(find.text('ذخیره ویرایش'));
    await tester.pump();

    expect(_value, 'یکی');
    expect(find.text('ذخیره نشد؛ دوباره امتحان کنید'), findsOneWidget);
    expect(find.text('ذخیره نشد؛ تلاش دوباره'), findsOneWidget);
    await tester.pump(const Duration(seconds: 10));
    expect(saves, 1, reason: 'a failure is not retried in a loop');

    fail = false;
    await tester.tap(find.text('ذخیره نشد؛ تلاش دوباره'));
    await tester.pump();
    expect(saves, 2);
    expect(find.text('ذخیره شد'), findsOneWidget);
    await tester.pumpWidget(const SizedBox.shrink());
  });

  testWidgets('undo and redo follow edits', (tester) async {
    await tester.pumpWidget(
      _host(text: 'یک', onSave: (_) async => _ok),
    );
    expect(_enabled(tester, 'واگرد'), isFalse);
    await _type(tester, 'یکی');
    await tester.pump(const Duration(seconds: 1));
    expect(_enabled(tester, 'واگرد'), isTrue);

    await _tap(tester, 'واگرد');
    expect(_value, 'یک');
    expect(_enabled(tester, 'بازگرد'), isTrue);
    await _tap(tester, 'بازگرد');
    expect(_value, 'یکی');
  });

  testWidgets('find counts matches and replace all rewrites them', (
    tester,
  ) async {
    await tester.pumpWidget(
      _host(
        text: 'سلام دنیا\nسلام جلسه\nخداحافظ',
        onSave: (_) async => _ok,
      ),
    );
    await _tap(tester, 'جستجو و جایگزینی');
    await tester.enterText(find.byType(TextField).at(0), 'سلام');
    await tester.pump();
    expect(find.text('۱ از ۲'), findsOneWidget);

    await _tap(tester, 'مورد بعدی');
    expect(find.text('۲ از ۲'), findsOneWidget);
    await _tap(tester, 'مورد بعدی');
    expect(find.text('۱ از ۲'), findsOneWidget);

    await tester.enterText(find.byType(TextField).at(1), 'درود');
    await tester.pump();
    await tester.tap(find.text('همه'));
    await tester.pumpAndSettle();

    expect(_value, 'درود دنیا\nدرود جلسه\nخداحافظ');
    expect(find.text('۲ مورد جایگزین شد'), findsOneWidget);
    expect(find.text('ذخیره ویرایش'), findsOneWidget);
    await tester.pumpWidget(const SizedBox.shrink());
  });

  testWidgets('find without matches disables replacing', (tester) async {
    await tester.pumpWidget(
      _host(text: 'یک', onSave: (_) async => _ok),
    );
    await _tap(tester, 'جستجو و جایگزینی');
    await tester.enterText(find.byType(TextField).at(0), 'نیست');
    await tester.pump();

    expect(find.text('موردی نیست'), findsOneWidget);
    expect(
      tester
          .widget<OutlinedButton>(
            find.ancestor(
              of: find.text('همه'),
              matching: find.byType(OutlinedButton),
            ),
          )
          .onPressed,
      isNull,
    );
  });

  testWidgets('tidy unifies Arabic letters and spaces and drops blank lines', (
    tester,
  ) async {
    await tester.pumpWidget(
      _host(text: 'يك', onSave: (_) async => _ok),
    );
    await _type(tester, '  كتاب   جلسه \n\n  يك  ');
    await _tap(tester, 'یکدست‌سازی نویسه‌ها و فاصله‌ها');
    expect(_value, 'کتاب جلسه\nیک');
    await tester.pumpWidget(const SizedBox.shrink());
  });

  testWidgets('delete line and join lines work on the cursor line', (
    tester,
  ) async {
    await tester.pumpWidget(
      _host(text: 'یک\nدو\nسه', onSave: (_) async => _ok),
    );
    final field = tester.widget<TextField>(_field);

    field.controller!.selection = const TextSelection.collapsed(offset: 5);
    await tester.pump();
    await _tap(tester, 'حذف خط');
    expect(_value, 'یک\nسه');

    field.controller!.selection = const TextSelection.collapsed(offset: 1);
    await tester.pump();
    await _tap(tester, 'ادغام با خط بعد');
    expect(_value, 'یک سه');

    await tester.pumpWidget(const SizedBox.shrink());
  });

  testWidgets('deleting the last line removes its line break', (tester) async {
    await tester.pumpWidget(
      _host(text: 'یک\nدو', onSave: (_) async => _ok),
    );
    final field = tester.widget<TextField>(_field);
    field.controller!.selection = const TextSelection.collapsed(offset: 5);
    await tester.pump();
    await _tap(tester, 'حذف خط');
    expect(_value, 'یک');
  });

  testWidgets('read-only mode shows the text and blocks every edit', (
    tester,
  ) async {
    await tester.pumpWidget(
      _host(
        text: 'یک\nدو',
        readOnly: true,
        notice: 'در حال ارسال',
        onSave: (_) async => _ok,
      ),
    );
    expect(find.text('در حال ارسال'), findsOneWidget);
    expect(tester.widget<TextField>(_field).readOnly, isTrue);
    for (final tooltip in [
      'حذف خط',
      'ادغام با خط بعد',
      'یکدست‌سازی نویسه‌ها و فاصله‌ها',
    ]) {
      expect(_enabled(tester, tooltip), isFalse);
    }
    expect(_enabled(tester, 'کپی'), isTrue);
  });

  Future<NavigatorState> openEditor(
    WidgetTester tester,
    Future<TranscriptSave> Function(String) onSave,
  ) async {
    await tester.pumpWidget(
      _host(text: 'یک', onOpenEditor: () {}, onSave: onSave),
    );
    await tester.tap(find.text('open'));
    await tester.pumpAndSettle();
    return tester.state<NavigatorState>(find.byType(Navigator));
  }

  testWidgets('leaving with pending edits saves and sends them first', (
    tester,
  ) async {
    final saves = <String>[];
    final navigator = await openEditor(tester, (text) async {
      saves.add(text);
      return _ok;
    });
    await _type(tester, 'یکی');

    await navigator.maybePop();
    await tester.pumpAndSettle();

    expect(saves, ['یکی']);
    expect(find.text('open'), findsOneWidget);
  });

  testWidgets('leaving stays on the page when the save fails', (tester) async {
    final navigator = await openEditor(tester, (_) async => _failed);
    await _type(tester, 'یکی');

    await navigator.maybePop();
    await tester.pumpAndSettle();

    expect(find.text('open'), findsNothing);
    expect(_value, 'یکی');
    expect(find.text('ذخیره نشد؛ تلاش دوباره'), findsOneWidget);
    await tester.pumpWidget(const SizedBox.shrink());
  });

  testWidgets('a clean editor leaves at once without saving', (tester) async {
    var saves = 0;
    final navigator = await openEditor(tester, (_) async {
      saves++;
      return _ok;
    });
    await navigator.maybePop();
    await tester.pumpAndSettle();
    expect(saves, 0);
    expect(find.text('open'), findsOneWidget);
  });

  testWidgets('a new stored text replaces a clean editor but not an edit', (
    tester,
  ) async {
    final stored = ValueNotifier('یک');
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ValueListenableBuilder<String>(
            valueListenable: stored,
            builder: (context, text, _) => Column(
              children: [
                Expanded(
                  child: TranscriptEditor(
                    savedText: text,
                    onSave: (_) async => _ok,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );

    stored.value = 'یک\nدو';
    await tester.pump();
    expect(_value, 'یک\nدو');

    await _type(tester, 'نوشتهٔ من');
    stored.value = 'یک\nدو\nسه';
    await tester.pump();
    expect(_value, 'نوشتهٔ من');
    expect(find.text('ذخیره ویرایش'), findsOneWidget);
    await tester.pumpWidget(const SizedBox.shrink());
  });
}
