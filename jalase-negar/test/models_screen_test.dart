import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/core/models/model_catalog.dart';
import 'package:jalase_negar/core/models/model_spec.dart';
import 'package:jalase_negar/features/models/application/models_controller.dart';
import 'package:jalase_negar/features/models/presentation/models_screen.dart';

class _Models extends ModelsController {
  _Models(this._ready, {this.tinyAsrInstalled = false, this.pack});
  final ModelSpec? pack;
  final bool _ready;
  final bool tinyAsrInstalled;
  @override
  Future<void> refresh() async {}

  String? chosen;
  @override
  Future<void> selectLanguage(String modelId, String language) async {
    chosen = language;
  }

  var installs = 0;
  final selects = <String>[];

  @override
  ModelsState build() => ModelsState(
    loading: false,
    engineAvailable: _ready,
    items: [
      for (final spec in ModelCatalog.requiredFor(
        pack ??
            (tinyAsrInstalled
                ? ModelCatalog.tinyAsrAr
                : ModelCatalog.tinyAsrEnFa),
      ))
        ModelItemState(spec: spec, installed: _ready, selected: _ready),
      if (tinyAsrInstalled)
        ModelItemState(
          spec: ModelCatalog.tinyAsrEnFa,
          installed: true,
          selected: false,
        ),
    ],
  );

  @override
  Future<void> installAll({String? packId}) async => installs++;

  @override
  Future<void> select(String modelId) async => selects.add(modelId);
}

Future<_Models> _open(
  WidgetTester tester, {
  required bool ready,
  bool tinyAsrInstalled = false,
  ModelSpec? pack,
}) async {
  final fake = _Models(ready, tinyAsrInstalled: tinyAsrInstalled, pack: pack);
  await tester.pumpWidget(
    ProviderScope(
      overrides: [modelsControllerProvider.overrideWith(() => fake)],
      child: MaterialApp(
        theme: buildAppTheme(),
        home: const Directionality(
          textDirection: TextDirection.rtl,
          child: ModelsScreen(),
        ),
      ),
    ),
  );
  return fake;
}

void main() {
  for (final spec in ModelCatalog.tinyAsrModels) {
    testWidgets('offers every language for ${spec.id}', (tester) async {
      final fake = await _open(tester, ready: true, pack: spec);
      final dropdown = tester.widget<DropdownButton<String>>(
        find.byType(DropdownButton<String>),
      );
      expect(dropdown.value, spec.defaultLanguage);
      expect(dropdown.items!.map((item) => item.value), spec.languages);
      for (final item in dropdown.items!) {
        expect((item.child as Text).data, matches(RegExp(r'[آ-ی]')));
        dropdown.onChanged!(item.value);
        expect(fake.chosen, item.value);
      }
      expect(fake.installs, 0);
    });
  }

  final pack = ModelCatalog.tinyAsrAr;
  for (final missing in ModelCatalog.requiredFor(pack)) {
    test('requires ${missing.id} even with the active pack selected', () {
      final state = ModelsState(
        loading: false,
        items: [
          for (final spec in ModelCatalog.requiredFor(pack))
            ModelItemState(
              spec: spec,
              installed: spec != missing,
              selected: spec == pack,
            ),
        ],
      );
      expect(state.ready, isFalse);
      expect(state.allInstalled, isFalse);
      expect(state.progress, lessThan(1));
      expect(state.target, same(pack));
    });
  }

  testWidgets('shows one install-all action before anything is installed', (
    tester,
  ) async {
    final fake = await _open(tester, ready: false);
    await tester.tap(find.text('دانلود مدل‌ها'));
    expect(fake.installs, 1);
    expect(
      find.textContaining(RegExp('tinyasr|تاینی', caseSensitive: false)),
      findsNothing,
    );
    expect(find.text('پیشنهادی'), findsNothing);
  });

  testWidgets('shows only the ready state once everything is active', (
    tester,
  ) async {
    await _open(tester, ready: true);
    expect(find.text('دانلود مدل‌ها'), findsNothing);
  });

  testWidgets('selects the last Arabic dialect on a narrow phone', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(320, 640);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final fake = await _open(tester, ready: true, tinyAsrInstalled: true);
    final menu = find.byType(DropdownButton<String>);
    await tester.ensureVisible(menu);
    await tester.pumpAndSettle();
    expect(tester.widget<DropdownButton<String>>(menu).items, hasLength(12));
    await tester.tap(menu);
    await tester.pumpAndSettle();
    final choice = find.text('عربی موریتانیایی').last;
    await tester.ensureVisible(choice);
    await tester.pumpAndSettle();
    await tester.tap(choice);
    await tester.pumpAndSettle();
    expect(fake.chosen, 'ar-MR');
    expect(fake.installs, 0);
    expect(tester.takeException(), isNull);
  });

  testWidgets('selects an installed model from the active-model list', (
    tester,
  ) async {
    final fake = await _open(tester, ready: true, tinyAsrInstalled: true);
    await tester.ensureVisible(find.text('فارسی و انگلیسی'));
    await tester.tap(find.text('فارسی و انگلیسی'));
    await tester.pump();
    expect(fake.selects, [ModelCatalog.tinyAsrEnFa.id]);
  });
}
