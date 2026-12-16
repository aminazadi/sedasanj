import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/core/models/model_catalog.dart';
import 'package:jalase_negar/features/models/application/models_controller.dart';
import 'package:jalase_negar/features/models/presentation/models_screen.dart';

class _Models extends ModelsController {
  _Models(this._ready, {this.tinyAsrInstalled = false});
  final bool _ready;
  final bool tinyAsrInstalled;
  var installs = 0;
  final selects = <String>[];

  @override
  ModelsState build() => ModelsState(
    loading: false,
    items: [
      for (final spec in ModelCatalog.all)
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
  Future<void> installAll({bool? useTinyAsr, String? packId}) async =>
      installs++;

  @override
  Future<void> select(String modelId) async => selects.add(modelId);
}

Future<_Models> _open(
  WidgetTester tester, {
  required bool ready,
  bool tinyAsrInstalled = false,
}) async {
  final fake = _Models(ready, tinyAsrInstalled: tinyAsrInstalled);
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
  testWidgets('shows one install-all action before anything is installed', (
    tester,
  ) async {
    final fake = await _open(tester, ready: false);
    expect(find.text('دانلود، نصب و فعال‌سازی'), findsOneWidget);
    expect(find.text('پیشنهادی'), findsNothing);
    expect(find.text('مدل رونویسی فعال'), findsOneWidget);
    await tester.tap(find.text('نصب و فعال‌سازی شنوا'));
    expect(fake.installs, 1);
  });

  testWidgets('shows only the ready state once everything is active', (
    tester,
  ) async {
    await _open(tester, ready: true);
    expect(find.text('تمامی موارد لازم دانلود شده‌اند'), findsOneWidget);
    expect(find.text('نصب و فعال‌سازی شنوا'), findsNothing);
  });

  testWidgets('selects an installed model from the active-model list', (
    tester,
  ) async {
    final fake = await _open(tester, ready: true, tinyAsrInstalled: true);
    await tester.ensureVisible(find.text('تاینی · فارسی، انگلیسی'));
    await tester.tap(find.text('تاینی · فارسی، انگلیسی'));
    await tester.pump();
    expect(fake.selects, [ModelCatalog.tinyAsrEnFa.id]);
  });
}
