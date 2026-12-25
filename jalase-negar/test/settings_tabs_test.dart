import 'package:flutter/material.dart' hide ConnectionState;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/app/theme.dart';
import 'package:jalase_negar/app/widgets/ss_widgets.dart';
import 'package:jalase_negar/core/models/model_catalog.dart';
import 'package:jalase_negar/features/models/application/models_controller.dart';
import 'package:jalase_negar/features/settings/application/connection_controller.dart';
import 'package:jalase_negar/features/settings/application/org_access.dart';
import 'package:jalase_negar/features/settings/presentation/settings_screen.dart';

class _Disconnected extends ConnectionController {
  @override
  Future<ConnectionState> build() async => const ConnectionState();
}

class _ReadyModels extends ModelsController {
  @override
  ModelsState build() => ModelsState(
    loading: false,
    items: [
      for (final spec in ModelCatalog.all)
        ModelItemState(spec: spec, installed: true, selected: true),
      // A ready state needs a selected ASR model; Shenava is retired, so a
      // legacy (non-TinyASR) bundle stands in for the ready tab in tests that
      // run without a bundled TinyASR library.
      ModelItemState(
        spec: ModelCatalog.shenavaKoochikRnnt,
        installed: true,
        selected: true,
      ),
    ],
  );
}

void main() {
  testWidgets('settings are split into recording, speakers, organization, '
      'models and app tabs', (tester) async {
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          connectionControllerProvider.overrideWith(_Disconnected.new),
          // A disconnected device: the organization tab offers its ways in.
          orgAccessProvider.overrideWith(
            (ref) async =>
                const OrgAccess(kind: OrgAccessKind.none, sendToOrg: false),
          ),
          modelsControllerProvider.overrideWith(_ReadyModels.new),
        ],
        child: MaterialApp(
          theme: buildAppTheme(),
          home: const Directionality(
            textDirection: TextDirection.rtl,
            child: Scaffold(body: SettingsScreen()),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    for (final label in [
      'ضبط جلسات',
      'گویندگان',
      'اتصال به سازمان',
      'مدل‌ها',
      'ذخیره‌سازی',
      'نسخه اپ',
    ]) {
      expect(find.widgetWithText(Tab, label), findsOneWidget);
    }
    expect(find.byType(SwitchListTile), findsNothing);
    expect(
      find.ancestor(
        of: find.text('بعد از هر ضبط سؤال شود'),
        matching: find.byType(SsCard),
      ),
      findsOneWidget,
    );
    // Speaker detection has its own tab with a master switch; its sub-options
    // sit under it.
    await tester.tap(find.widgetWithText(Tab, 'گویندگان'));
    await tester.pumpAndSettle();
    expect(
      find.ancestor(
        of: find.text('تشخیص گویندگان'),
        matching: find.byType(SsCard),
      ),
      findsOneWidget,
    );
    // The account tab moved to the account hub; settings no longer carries it.
    expect(find.text('وضعیت اتصال'), findsNothing);

    // A disconnected device still sees the organization tab, offering the
    // pairing-code ways in rather than an empty panel.
    await tester.tap(find.widgetWithText(Tab, 'اتصال به سازمان'));
    await tester.pumpAndSettle();
    expect(find.textContaining('کد اتصال'), findsWidgets);

    await tester.tap(find.widgetWithText(Tab, 'مدل‌ها'));
    await tester.pumpAndSettle();
    expect(find.text('تمامی موارد لازم دانلود شده‌اند'), findsOneWidget);
  });
}
