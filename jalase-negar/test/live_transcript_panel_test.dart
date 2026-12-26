import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/features/recording/application/live_transcript_session.dart';
import 'package:jalase_negar/features/recording/presentation/live_transcript_panel.dart';

Widget host(ValueNotifier<LiveTranscriptState> state) => MaterialApp(
  locale: const Locale('fa'),
  home: Directionality(
    textDirection: TextDirection.rtl,
    child: Scaffold(
      body: SizedBox(height: 320, child: LiveTranscriptPanel(state: state)),
    ),
  ),
);

void main() {
  final entering = find.byWidgetPredicate(
    (w) => w is TweenAnimationBuilder<double> && w.key is ObjectKey,
  );

  testWidgets('revises only changed words and retains the running caret', (
    tester,
  ) async {
    final state = ValueNotifier(
      const LiveTranscriptState(
        phase: LivePhase.listening,
        speaking: true,
        lines: ['من امروز به خانه رفتم'],
      ),
    );
    await tester.pumpWidget(host(state));
    final caret = find.byKey(const ValueKey('caption-caret'));
    final caretElement = tester.element(caret);
    state.value = state.value.copyWith(lines: ['من فردا به خانه رفتم']);
    await tester.pump();
    expect(find.text('من فردا به خانه رفتم'), findsOneWidget);
    expect(entering, findsOneWidget);
    final first = tester.element(entering);
    await tester.pump(const Duration(milliseconds: 200));
    state.value = state.value.copyWith(lines: ['من فردا به خانه می‌روم']);
    await tester.pump();
    expect(entering, findsNWidgets(2));
    expect(tester.element(entering.first), same(first));
    expect(tester.element(caret), same(caretElement));
    await tester.pump(const Duration(milliseconds: 220));
    await tester.pump();
    expect(entering, findsOneWidget);
    state.value = state.value.copyWith(speaking: false);
    await tester.pumpAndSettle();
    expect(caret, findsNothing);
    expect(entering, findsNothing);
  });

  testWidgets('retains shifted rows and springs only the late sound', (
    tester,
  ) async {
    final state = ValueNotifier(
      const LiveTranscriptState(
        phase: LivePhase.listening,
        lines: ['۰', '۱', '۲', 'من من گفتم', '۴', '۵'],
      ),
    );
    await tester.pumpWidget(host(state));
    final retained = tester.element(find.text('من من گفتم'));
    state.value = state.value.copyWith(
      lines: ['۱', '۲', 'من [صدای خنده] من گفتم', '۴', '۵', '۶'],
    );
    await tester.pump();
    expect(tester.element(find.text('من [صدای خنده] من گفتم')), same(retained));
    expect(entering, findsNWidgets(2));
    await tester.pumpAndSettle();
    expect(entering, findsNothing);
  });

  testWidgets('keeps a wrapped RTL sound label together as one edit', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(210, 420));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    final state = ValueNotifier(
      const LiveTranscriptState(
        phase: LivePhase.listening,
        lines: ['اینجا جلسه تمام شد'],
      ),
    );
    await tester.pumpWidget(host(state));
    const marked = 'اینجا [صدای دست زدن حضار] جلسه تمام شد';
    state.value = state.value.copyWith(lines: [marked]);
    await tester.pump();
    expect(entering, findsOneWidget);
    final size = tester.getSize(find.text(marked));
    await tester.pumpAndSettle();
    expect(tester.getSize(find.text(marked)), size);
    expect(tester.takeException(), isNull);
  });

  testWidgets('shows all preview words immediately even on first speech', (
    tester,
  ) async {
    final state = ValueNotifier(
      const LiveTranscriptState(phase: LivePhase.listening),
    );
    await tester.pumpWidget(host(state));
    const phrase = 'این نخستین جمله برای آزمایش است';
    state.value = state.value.copyWith(lines: [phrase], speaking: true);
    await tester.pump();
    expect(find.text(phrase), findsOneWidget);
    await tester.pump(const Duration(milliseconds: 120));
    state.value = state.value.copyWith(lines: ['این جمله برای آزمایش است']);
    await tester.pump();
    expect(entering, findsNWidgets(5));
    await tester.pump(const Duration(milliseconds: 300));
    await tester.pump();
    expect(entering, findsNothing);
  });

  testWidgets('says the model is loading while preparing', (tester) async {
    final state = ValueNotifier(
      const LiveTranscriptState(phase: LivePhase.preparing),
    );
    await tester.pumpWidget(host(state));
    await tester.pump(const Duration(seconds: 3));
    expect(find.text('متن زنده'), findsOneWidget);
    expect(find.text('در حال آماده‌سازی…'), findsOneWidget);
    expect(
      find.textContaining('ضبط از همین حالا انجام می‌شود'),
      findsOneWidget,
    );
  });

  testWidgets('invites speech when live and empty', (tester) async {
    final state = ValueNotifier(
      const LiveTranscriptState(phase: LivePhase.listening),
    );
    await tester.pumpWidget(host(state));
    await tester.pump(const Duration(seconds: 3));
    expect(find.text('زنده'), findsOneWidget);
    expect(find.textContaining('شروع به صحبت کنید'), findsOneWidget);
  });

  testWidgets('shows the live lines and cue without a retranscription hint', (
    tester,
  ) async {
    final state = ValueNotifier(
      const LiveTranscriptState(
        phase: LivePhase.listening,
        lines: ['سلام به همه', 'بریم سراغ دستور جلسه'],
        speaking: true,
      ),
    );
    await tester.pumpWidget(host(state));
    expect(find.text('سلام به همه'), findsOneWidget);
    expect(find.text('بریم سراغ دستور جلسه'), findsOneWidget);
    expect(find.text('در حال شنیدن…'), findsOneWidget);
    expect(find.textContaining('رونویسی کامل'), findsNothing);
  });

  testWidgets('follows new lines as they arrive', (tester) async {
    final state = ValueNotifier(
      LiveTranscriptState(
        phase: LivePhase.listening,
        lines: [for (var i = 0; i < 40; i++) 'جمله شماره $i'],
      ),
    );
    await tester.pumpWidget(host(state));
    await tester.pumpAndSettle();
    state.value = state.value.copyWith(
      lines: [...state.value.lines, 'آخرین جمله'],
    );
    await tester.pumpAndSettle();
    expect(find.text('آخرین جمله'), findsOneWidget);
  });

  testWidgets('shows the failure note and keeps it readable', (tester) async {
    final state = ValueNotifier(
      const LiveTranscriptState(
        phase: LivePhase.failed,
        note: 'مدل بارگذاری نشد',
      ),
    );
    await tester.pumpWidget(host(state));
    await tester.pump(const Duration(seconds: 3));
    expect(find.text('متوقف شد'), findsOneWidget);
    expect(find.text('مدل بارگذاری نشد'), findsOneWidget);
  });

  testWidgets('shows the lag note under existing lines', (tester) async {
    final state = ValueNotifier(
      const LiveTranscriptState(
        phase: LivePhase.lagging,
        lines: ['سلام'],
        note: 'متن زنده کمی عقب است؛ ضبط بدون مشکل ادامه دارد.',
      ),
    );
    await tester.pumpWidget(host(state));
    expect(find.text('کمی عقب است'), findsOneWidget);
    expect(find.textContaining('ضبط بدون مشکل ادامه دارد'), findsOneWidget);
  });

  testWidgets('types a new line out, newest words first faint', (tester) async {
    final state = ValueNotifier(
      const LiveTranscriptState(phase: LivePhase.listening, lines: ['سلام']),
    );
    await tester.pumpWidget(host(state));
    const sentence =
        'این یک جمله‌ی نسبتاً بلند برای تایپ است که باید کمی طول بکشد تا کامل شود و '
        'هنوز ادامه دارد و ادامه دارد';
    state.value = state.value.copyWith(lines: [...state.value.lines, sentence]);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 32));
    expect(find.textContaining('این یک'), findsOneWidget);
    expect(find.textContaining('ادامه دارد و ادامه دارد'), findsNothing);
    await tester.pump(const Duration(seconds: 2));
    expect(find.textContaining('ادامه دارد و ادامه دارد'), findsOneWidget);
  });

  testWidgets('only the last lines are kept on screen', (tester) async {
    final state = ValueNotifier(
      const LiveTranscriptState(phase: LivePhase.listening, lines: ['اول']),
    );
    await tester.pumpWidget(host(state));
    final burst = [for (var i = 0; i < 20; i++) 'جمله‌ی شماره $i است'];
    state.value = state.value.copyWith(lines: [...state.value.lines, ...burst]);
    await tester.pump();
    await tester.pump(const Duration(seconds: 3));
    await tester.pump(const Duration(milliseconds: 100));
    expect(find.textContaining(burst.last), findsOneWidget);
    expect(find.text('اول'), findsNothing);
  });

  testWidgets('the bare panel shows the text without header or frame', (
    tester,
  ) async {
    final state = ValueNotifier(
      const LiveTranscriptState(phase: LivePhase.listening),
    );
    await tester.pumpWidget(
      MaterialApp(
        locale: const Locale('fa'),
        home: Directionality(
          textDirection: TextDirection.rtl,
          child: Scaffold(
            body: SizedBox(
              height: 230,
              child: LiveTranscriptPanel(state: state, bare: true),
            ),
          ),
        ),
      ),
    );
    await tester.pump(const Duration(seconds: 3));
    expect(find.text('متن زنده'), findsNothing);
    expect(find.text('زنده'), findsNothing);
    // The empty state still tells the user what to do.
    expect(find.textContaining('شروع به صحبت کنید'), findsOneWidget);
  });
}
