import 'package:flutter/material.dart' hide ConnectionState;
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/platform/api_client.dart';
import 'package:jalase_negar/features/catalog/application/catalog_providers.dart';
import 'package:jalase_negar/core/platform/platform_config.dart';
import 'package:jalase_negar/features/meetings/data/meeting.dart';
import 'package:jalase_negar/features/meetings/presentation/meeting_output_tab.dart';
import 'package:jalase_negar/features/plans/data/billing_models.dart';
import 'package:jalase_negar/features/settings/application/connection_controller.dart';

const _connection = PlatformConnection(
  serverUrl: 'https://example.test',
  userName: 'کاربر',
  tenantName: '',
  tokenPrefix: 'abc',
  personal: true,
);

class _Disconnected extends ConnectionController {
  @override
  Future<ConnectionState> build() async => const ConnectionState();
}

class _Connected extends ConnectionController {
  @override
  Future<ConnectionState> build() async =>
      const ConnectionState(connection: _connection);
}

Future<void> _pump(
  WidgetTester tester, {
  required List<Override> overrides,
  String outputTypeCode = kBuiltinOutputType,
  // A processing state draws the looping [SsProcessingMark], so `pumpAndSettle`
  // would wait for an animation that never ends.
  bool settle = true,
}) async {
  await tester.pumpWidget(
    ProviderScope(
      overrides: overrides,
      child: MaterialApp(
        home: Directionality(
          textDirection: TextDirection.rtl,
          child: Scaffold(
            body: MeetingOutputTab(
              remoteMeetingId: 'remote-1',
              outputTypeCode: outputTypeCode,
            ),
          ),
        ),
      ),
    ),
  );
  if (settle) {
    await tester.pumpAndSettle();
  } else {
    // Let the providers' futures resolve, then draw a frame.
    for (var i = 0; i < 6; i++) {
      await tester.pump(const Duration(milliseconds: 20));
    }
  }
}

void main() {
  testWidgets('shows a completed category document after polling', (
    tester,
  ) async {
    var done = false;
    var detailReads = 0;
    await _pump(
      tester,
      settle: false,
      outputTypeCode: 'lecture_notes',
      overrides: [
        connectionControllerProvider.overrideWith(_Connected.new),
        usageProvider.overrideWith(
          (ref) async => const UsageInfo(unlimited: false, exhausted: false),
        ),
        meetingMinutesProvider(
          'remote-1',
        ).overrideWith((ref) async => const MinutesResult(status: 'complete')),
        meetingDocumentsProvider('remote-1').overrideWith(
          (ref) async => [
            DocumentInfo(
              id: 'doc-1',
              outputType: 'lecture_notes',
              status: done ? 'done' : 'running',
              progressPct: done ? 100 : 40,
              selectedVersion: done ? 1 : null,
            ),
          ],
        ),
        documentDetailProvider('doc-1').overrideWith((ref) async {
          detailReads++;
          return DocumentDetail(
            info: DocumentInfo(
              id: 'doc-1',
              outputType: 'lecture_notes',
              status: done ? 'done' : 'running',
              progressPct: done ? 100 : 40,
              selectedVersion: done ? 1 : null,
            ),
            markdown: done ? '# نتیجه\n\nمتن آماده' : null,
          );
        }),
        outputTypesProvider.overrideWith((ref) => Stream.value(const [])),
      ],
    );
    expect(find.textContaining('در حال ساخت سند'), findsWidgets);
    done = true;
    await tester.pump(const Duration(seconds: 5));
    for (var i = 0; i < 10; i++) {
      await tester.pump(const Duration(milliseconds: 50));
    }
    expect(detailReads, greaterThan(1));
    expect(find.textContaining('متن آماده'), findsOneWidget);
    expect(find.textContaining('در حال ساخت سند'), findsNothing);
  });

  testWidgets('asks a signed-out account to sign in', (tester) async {
    await _pump(
      tester,
      overrides: [connectionControllerProvider.overrideWith(_Disconnected.new)],
    );

    expect(
      find.text('برای ساخت خروجی وارد حساب شوید یا به سازمان متصل شوید.'),
      findsOneWidget,
    );
    expect(find.text('اتصال به صداسنج'), findsOneWidget);
    expect(find.text('صورت‌جلسه'), findsNothing);
  });

  testWidgets('the categories open in a drawer beside the sign-in button', (
    tester,
  ) async {
    await _pump(
      tester,
      overrides: [
        connectionControllerProvider.overrideWith(_Disconnected.new),
        outputTypesProvider.overrideWith(
          (ref) => Stream.value(const [
            OutputTypeInfo(
              code: 'counseling',
              title: 'گزارش مشاوره',
              description: 'خلاصهٔ جلسهٔ مشاوره',
              automatic: false,
              fields: [],
            ),
            OutputTypeInfo(
              code: 'sales',
              title: 'گزارش فروش',
              description: '',
              automatic: false,
              fields: [],
            ),
          ]),
        ),
      ],
    );

    // The list is behind a button now, next to «ورود», not spread over the tab.
    expect(find.text('گزارش مشاوره'), findsNothing);
    expect(find.text('اتصال به صداسنج'), findsOneWidget);
    expect(find.text('دسته‌های خروجی'), findsOneWidget);

    await tester.tap(find.text('دسته‌های خروجی'));
    await tester.pumpAndSettle();
    expect(find.text('گزارش مشاوره'), findsOneWidget);
    expect(find.text('گزارش فروش'), findsOneWidget);

    await tester.enterText(find.byType(TextField), 'فروش');
    await tester.pumpAndSettle();
    expect(find.text('گزارش مشاوره'), findsNothing);
    expect(find.text('گزارش فروش'), findsOneWidget);

    await tester.tap(find.text('بستن'));
    await tester.pumpAndSettle();
    expect(find.text('گزارش فروش'), findsNothing);
  });

  testWidgets(
    'keeps the output visible and offers a plan when hours are used up',
    (tester) async {
      await _pump(
        tester,
        overrides: [
          connectionControllerProvider.overrideWith(_Connected.new),
          usageProvider.overrideWith(
            (ref) async => const UsageInfo(unlimited: false, exhausted: true),
          ),
        ],
      );

      expect(find.textContaining('ساعت پلن تمام شده است'), findsOneWidget);
      expect(find.text('پلن و مصرف'), findsOneWidget);
      expect(find.text('صورت‌جلسه'), findsOneWidget);
    },
  );

  testWidgets(
    'keeps the output visible with a banner when the plan check fails',
    (tester) async {
      await _pump(
        tester,
        overrides: [
          connectionControllerProvider.overrideWith(_Connected.new),
          usageProvider.overrideWith(
            (ref) async => throw const ApiException(
              message: 'خطای سرور (500)؛ کمی بعد دوباره تلاش کنید.',
              statusCode: 500,
            ),
          ),
          meetingMinutesProvider('remote-1').overrideWith(
            (ref) async => const MinutesResult(
              status: 'ready',
              markdown: 'صورت‌جلسه آماده است',
            ),
          ),
          meetingDocumentsProvider(
            'remote-1',
          ).overrideWith((ref) async => const []),
          outputTypesProvider.overrideWith((ref) => Stream.value(const [])),
        ],
      );

      expect(find.textContaining('HTTP 500'), findsOneWidget);
      expect(find.text('بررسی دوباره'), findsOneWidget);
      expect(find.text('صورت‌جلسه آماده است'), findsOneWidget);
    },
  );

  testWidgets(
    'a revoked device asks to sign in again instead of showing output',
    (tester) async {
      await _pump(
        tester,
        overrides: [
          connectionControllerProvider.overrideWith(_Connected.new),
          usageProvider.overrideWith(
            (ref) async => throw const ApiException(
              message: 'توکن ابطال شده است',
              code: 'unauthorized',
              statusCode: 401,
              requiresReconnect: true,
            ),
          ),
        ],
      );

      expect(find.textContaining('نشست این دستگاه معتبر نیست'), findsOneWidget);
      expect(find.text('صورت‌جلسه'), findsNothing);
    },
  );

  testWidgets('shows the stage and percent while the minutes are being built', (
    tester,
  ) async {
    await _pump(
      tester,
      overrides: [
        connectionControllerProvider.overrideWith(_Connected.new),
        usageProvider.overrideWith(
          (ref) async => const UsageInfo(unlimited: false, exhausted: false),
        ),
        meetingMinutesProvider('remote-1').overrideWith(
          (ref) async => const MinutesResult(
            status: 'processing',
            processing: true,
            progressPct: 80,
            progressDetail: 'در حال تهیه صورت‌جلسه',
          ),
        ),
        meetingDocumentsProvider(
          'remote-1',
        ).overrideWith((ref) async => const []),
        outputTypesProvider.overrideWith((ref) => Stream.value(const [])),
      ],
      settle: false,
    );

    expect(find.text('در حال تهیه صورت‌جلسه'), findsOneWidget);
    expect(find.textContaining('۸۰٪'), findsOneWidget);
    // The "check back later" wording belongs to meetings the server has not
    // started on; a running one must not read as if nothing were happening.
    expect(find.textContaining('هنوز آماده نیست'), findsNothing);
  });

  testWidgets('a stopped meeting says so instead of asking to wait', (
    tester,
  ) async {
    await _pump(
      tester,
      overrides: [
        connectionControllerProvider.overrideWith(_Connected.new),
        usageProvider.overrideWith(
          (ref) async => const UsageInfo(unlimited: false, exhausted: false),
        ),
        meetingMinutesProvider('remote-1').overrideWith(
          (ref) async => const MinutesResult(
            status: 'failed_terminal',
            errorCode: 'meeting_provider_timeout',
          ),
        ),
        meetingDocumentsProvider(
          'remote-1',
        ).overrideWith((ref) async => const []),
        outputTypesProvider.overrideWith((ref) => Stream.value(const [])),
      ],
    );

    expect(find.textContaining('meeting_provider_timeout'), findsOneWidget);
    expect(find.textContaining('تلاش مجدد'), findsOneWidget);
    expect(find.textContaining('هنوز آماده نیست'), findsNothing);
  });

  testWidgets(
    'the chosen category names the first tab and holds its document',
    (tester) async {
      await _pump(
        tester,
        outputTypeCode: 'lecture_notes',
        overrides: [
          connectionControllerProvider.overrideWith(_Connected.new),
          usageProvider.overrideWith(
            (ref) async => const UsageInfo(unlimited: false, exhausted: false),
          ),
          meetingMinutesProvider('remote-1').overrideWith(
            (ref) async => const MinutesResult(status: 'complete'),
          ),
          meetingDocumentsProvider('remote-1').overrideWith(
            (ref) async => const [
              DocumentInfo(
                id: 'doc-1',
                outputType: 'lecture_notes',
                status: 'done',
                progressPct: 100,
              ),
            ],
          ),
          documentDetailProvider('doc-1').overrideWith(
            (ref) async => const DocumentDetail(
              info: DocumentInfo(
                id: 'doc-1',
                outputType: 'lecture_notes',
                status: 'done',
                progressPct: 100,
              ),
              markdown: '# تقریر درس\n\n## خلاصه\nمتن تقریر.',
            ),
          ),
          outputTypesProvider.overrideWith(
            (ref) => Stream.value(const [
              OutputTypeInfo(
                code: 'lecture_notes',
                title: 'تقریر دروس حوزوی',
                description: '',
                automatic: false,
                fields: [],
              ),
            ]),
          ),
        ],
      );

      // The tab carries the category's name, not «صورت‌جلسه», and the document
      // is rendered inside it rather than hidden behind the accounts tab.
      expect(find.widgetWithText(Tab, 'تقریر دروس حوزوی'), findsOneWidget);
      expect(find.widgetWithText(Tab, 'صورت‌جلسه'), findsNothing);
      expect(find.widgetWithText(Tab, 'سایر اسناد'), findsOneWidget);
      expect(find.text('تقریر درس'), findsOneWidget);
      expect(find.textContaining('متن تقریر.'), findsOneWidget);
      expect(find.textContaining('هنوز آماده نیست'), findsNothing);
    },
  );

  testWidgets(
    'the category tab says the percentage while its document is built',
    (tester) async {
      await _pump(
        tester,
        outputTypeCode: 'lecture_notes',
        settle: false,
        overrides: [
          connectionControllerProvider.overrideWith(_Connected.new),
          usageProvider.overrideWith(
            (ref) async => const UsageInfo(unlimited: false, exhausted: false),
          ),
          meetingMinutesProvider('remote-1').overrideWith(
            (ref) async => const MinutesResult(status: 'complete'),
          ),
          meetingDocumentsProvider('remote-1').overrideWith(
            (ref) async => const [
              DocumentInfo(
                id: 'doc-1',
                outputType: 'lecture_notes',
                status: 'running',
                progressPct: 60,
              ),
            ],
          ),
          outputTypesProvider.overrideWith(
            (ref) => Stream.value(const [
              OutputTypeInfo(
                code: 'lecture_notes',
                title: 'تقریر دروس حوزوی',
                description: '',
                automatic: false,
                fields: [],
              ),
            ]),
          ),
        ],
      );

      expect(find.text('در حال ساخت سند «تقریر دروس حوزوی»'), findsOneWidget);
      expect(find.textContaining('۶۰٪'), findsOneWidget);
    },
  );

  testWidgets(
    'the category tab shows the meeting processing, not an empty tab',
    (tester) async {
      await _pump(
        tester,
        outputTypeCode: 'lecture_notes',
        settle: false,
        overrides: [
          connectionControllerProvider.overrideWith(_Connected.new),
          usageProvider.overrideWith(
            (ref) async => const UsageInfo(unlimited: false, exhausted: false),
          ),
          meetingMinutesProvider('remote-1').overrideWith(
            (ref) async => const MinutesResult(
              status: 'processing',
              processing: true,
              progressPct: 45,
              progressDetail: 'در حال تهیه صورت‌جلسه',
            ),
          ),
          meetingDocumentsProvider(
            'remote-1',
          ).overrideWith((ref) async => const []),
          outputTypesProvider.overrideWith(
            (ref) => Stream.value(const [
              OutputTypeInfo(
                code: 'lecture_notes',
                title: 'تقریر دروس حوزوی',
                description: '',
                automatic: false,
                fields: [],
              ),
            ]),
          ),
        ],
      );

      expect(find.text('در حال تهیه صورت‌جلسه'), findsOneWidget);
      expect(find.textContaining('۴۵٪'), findsOneWidget);
      expect(find.textContaining('هنوز ساخته نشده'), findsNothing);
    },
  );

  testWidgets('the other documents leave out the tab\'s own category', (
    tester,
  ) async {
    await _pump(
      tester,
      outputTypeCode: 'lecture_notes',
      overrides: [
        connectionControllerProvider.overrideWith(_Connected.new),
        usageProvider.overrideWith(
          (ref) async => const UsageInfo(unlimited: false, exhausted: false),
        ),
        meetingMinutesProvider(
          'remote-1',
        ).overrideWith((ref) async => const MinutesResult(status: 'complete')),
        meetingDocumentsProvider('remote-1').overrideWith(
          (ref) async => const [
            DocumentInfo(
              id: 'doc-1',
              outputType: 'lecture_notes',
              status: 'done',
              progressPct: 100,
            ),
            DocumentInfo(
              id: 'doc-2',
              outputType: 'counseling',
              status: 'done',
              progressPct: 100,
            ),
          ],
        ),
        documentDetailProvider('doc-1').overrideWith(
          (ref) async => const DocumentDetail(
            info: DocumentInfo(
              id: 'doc-1',
              outputType: 'lecture_notes',
              status: 'done',
              progressPct: 100,
            ),
            markdown: '# تقریر درس\n\nمتن.',
          ),
        ),
        outputTypesProvider.overrideWith(
          (ref) => Stream.value(const [
            OutputTypeInfo(
              code: 'lecture_notes',
              title: 'تقریر دروس حوزوی',
              description: '',
              automatic: false,
              fields: [],
            ),
            OutputTypeInfo(
              code: 'counseling',
              title: 'گزارش مشاوره',
              description: '',
              automatic: false,
              fields: [],
            ),
          ]),
        ),
      ],
    );

    await tester.tap(find.widgetWithText(Tab, 'سایر اسناد'));
    await tester.pumpAndSettle();

    expect(find.text('گزارش مشاوره'), findsOneWidget);
    // The category already shown in the first tab must not be listed again.
    expect(find.text('تقریر دروس حوزوی'), findsOneWidget);
  });

  testWidgets('shows the minutes and documents sub-tabs when entitled', (
    tester,
  ) async {
    await _pump(
      tester,
      overrides: [
        connectionControllerProvider.overrideWith(_Connected.new),
        usageProvider.overrideWith(
          (ref) async => const UsageInfo(unlimited: false, exhausted: false),
        ),
        meetingMinutesProvider('remote-1').overrideWith(
          (ref) async => const MinutesResult(
            status: 'ready',
            markdown: 'صورت‌جلسه آماده است',
          ),
        ),
        meetingDocumentsProvider(
          'remote-1',
        ).overrideWith((ref) async => const []),
        outputTypesProvider.overrideWith((ref) => Stream.value(const [])),
      ],
    );

    expect(find.widgetWithText(Tab, 'صورت‌جلسه'), findsOneWidget);
    expect(find.widgetWithText(Tab, 'سایر اسناد'), findsOneWidget);
    expect(find.text('صورت‌جلسه آماده است'), findsOneWidget);

    await tester.tap(find.widgetWithText(Tab, 'سایر اسناد'));
    await tester.pumpAndSettle();
    expect(find.text('ساخت سند در دستهٔ دیگر'), findsOneWidget);
  });
}
