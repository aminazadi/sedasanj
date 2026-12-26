import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:jalase_negar/core/db/app_database.dart';
import 'package:jalase_negar/core/models/model_catalog.dart';
import 'package:jalase_negar/core/providers.dart';
import 'package:jalase_negar/features/meetings/application/meeting_providers.dart';
import 'package:jalase_negar/features/meetings/data/meeting.dart';
import 'package:jalase_negar/features/meetings/presentation/audio_waveform_player.dart';
import 'package:jalase_negar/features/meetings/presentation/meeting_detail_screen.dart';
import 'package:jalase_negar/features/meetings/presentation/meetings_screen.dart';
import 'package:jalase_negar/features/models/application/models_controller.dart';
import 'package:jalase_negar/features/settings/application/connection_controller.dart'
    as connection;
import 'package:jalase_negar/features/settings/application/speaker_diarization_controller.dart';
import 'package:jalase_negar/features/upload/upload_controller.dart';
import 'package:jalase_negar/features/recording/application/recorder_controller.dart';
import 'package:sqflite/sqflite.dart';

void main() {
  for (final (status, identity) in [
    (
      MeetingStatus.recorded,
      'm|device-quiet-gain-v1|segmenter:silero-vad-live',
    ),
    (MeetingStatus.transcribed, null),
  ]) {
    testWidgets('shows only saved text and playback for ${status.name}', (
      tester,
    ) async {
      await _openDetail(
        tester,
        MeetingDetail(
          meeting: _meeting(status, identity: identity),
          segments: const [
            Segment(channel: 0, startMs: 500, endMs: 600, text: 'پایان'),
            Segment(channel: 0, startMs: 0, endMs: 400, text: 'سلام'),
          ],
        ),
      );

      expect(find.text('سلام\nپایان'), findsOneWidget);
      final saveStatus = find.text('ذخیره شد');
      final player = find.byType(AudioWaveformPlayer);
      expect(saveStatus, findsOneWidget);
      expect(
        tester.getBottomLeft(saveStatus).dy,
        lessThanOrEqualTo(tester.getTopLeft(player).dy),
      );
      expect(find.text('آماده پخش'), findsNothing);
      expect(find.text('در حال پخش'), findsNothing);
      expect(find.byTooltip('کپی'), findsOneWidget);
      expect(find.byTooltip('اشتراک‌گذاری متن'), findsOneWidget);
    });
  }

  testWidgets('keeps the player when no transcript was saved', (tester) async {
    await _openDetail(
      tester,
      MeetingDetail(meeting: _meeting(MeetingStatus.recorded), segments: []),
    );

    expect(find.textContaining('متنی ذخیره نشده است'), findsOneWidget);
    expect(find.byTooltip('کپی'), findsNothing);
    expect(find.byTooltip('اشتراک‌گذاری متن'), findsNothing);
  });

  testWidgets(
    'places the time in the status row and every control in the menu',
    (tester) async {
      tester.view.physicalSize = const Size(320, 640);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      addTearDown(() => playerTimes.value = null);
      final meeting = _meeting(MeetingStatus.recorded);
      await _openDetail(
        tester,
        MeetingDetail(
          meeting: meeting,
          segments: const [
            Segment(channel: 0, startMs: 0, endMs: 400, text: 'سلام'),
          ],
        ),
      );
      // Seed after opening: a previous screen's post-frame cleanup clears the
      // notifier during the first pump.
      playerTimes.value = (
        const Duration(seconds: 1),
        const Duration(seconds: 5),
      );
      await tester.pump();

      final player = find.byType(AudioWaveformPlayer);
      final waveform = find.descendant(
        of: player,
        matching: find.byWidgetPredicate(
          (widget) =>
              widget is GestureDetector &&
              widget.onHorizontalDragUpdate != null,
        ),
      );
      final timer = find.text('۰۰:۰۱ / ۰۰:۰۵');
      final more = find.byTooltip('امکانات پخش');
      final play = find.byTooltip('پخش فایل صوتی');

      expect(find.text(meeting.title), findsOneWidget);
      // The timer lives in the transcript status row, above the player.
      expect(
        tester.getBottomLeft(timer).dy,
        lessThanOrEqualTo(tester.getTopLeft(player).dy),
      );
      // Play, waveform and the vertical menu share one row.
      expect(
        (tester.getCenter(play).dy - tester.getCenter(waveform).dy).abs(),
        lessThan(1),
      );
      expect(
        tester.getCenter(play).dx,
        greaterThan(tester.getCenter(waveform).dx),
      );
      expect(
        tester.getCenter(waveform).dx,
        greaterThan(tester.getCenter(more).dx),
      );

      // Every playback feature lives in the menu.
      await tester.tap(more);
      await tester.pumpAndSettle();
      expect(find.text('سرعت پخش ۱×'), findsOneWidget);
      expect(find.text('سرعت پخش ۱.۲۵×'), findsOneWidget);
      expect(find.text('سرعت پخش ۱.۵×'), findsOneWidget);
      expect(find.text('سرعت پخش ۲×'), findsOneWidget);
      expect(find.text('اشتراک‌گذاری فایل صوتی'), findsOneWidget);
      await tester.pumpWidget(const SizedBox.shrink());
    },
  );

  testWidgets('title menu offers renaming and deleting the meeting', (
    tester,
  ) async {
    await _openDetail(
      tester,
      MeetingDetail(meeting: _meeting(MeetingStatus.recorded), segments: []),
    );

    await tester.tap(find.byTooltip('گزینه‌ها'));
    await tester.pumpAndSettle();
    expect(find.text('ویرایش عنوان'), findsOneWidget);
    expect(find.text('حذف جلسه'), findsOneWidget);

    await tester.tap(find.text('ویرایش عنوان'));
    await tester.pumpAndSettle();
    expect(find.text('ویرایش عنوان جلسه'), findsOneWidget);
    await tester.tap(find.text('انصراف'));
    await tester.pumpAndSettle();

    await tester.tap(find.byTooltip('گزینه‌ها'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('حذف جلسه'));
    await tester.pumpAndSettle();
    expect(find.textContaining('حذف شود؟'), findsOneWidget);
    await tester.tap(find.text('انصراف'));
    await tester.pumpAndSettle();
    await tester.pumpWidget(const SizedBox.shrink());
  });

  testWidgets('send icon shows only for text that was not sent', (
    tester,
  ) async {
    await _openDetail(
      tester,
      MeetingDetail(
        meeting: _meeting(MeetingStatus.recorded).copyWith(sendText: false),
        segments: const [
          Segment(channel: 0, startMs: 0, endMs: 400, text: 'سلام'),
        ],
      ),
    );
    await tester.tap(find.byTooltip('گزینه‌ها'));
    await tester.pumpAndSettle();
    final send = tester.widget<PopupMenuItem<String>>(
      find.widgetWithText(PopupMenuItem<String>, 'ارسال به صداسنج'),
    );
    expect(send.enabled, isTrue);
    expect(find.text('گوینده‌ها'), findsOneWidget);
  });

  for (final enabled in [false, true]) {
    testWidgets('speakers tab with analysis enabled=$enabled', (tester) async {
      await _openDetail(
        tester,
        MeetingDetail(
          meeting: _meeting(MeetingStatus.recorded),
          segments: const [
            Segment(channel: 0, startMs: 0, endMs: 400, text: 'سلام'),
          ],
        ),
        enableSpeakers: enabled,
      );
      await tester.tap(find.text('گوینده‌ها'));
      await tester.pumpAndSettle();
      expect(
        find.text('استخراج گوینده‌ها'),
        enabled ? findsOneWidget : findsNothing,
      );
      expect(
        find.byTooltip('ویرایش گوینده'),
        enabled ? findsNothing : findsOneWidget,
      );
    });
  }

  testWidgets('an unprocessed meeting keeps the transcript first', (
    tester,
  ) async {
    await _openDetail(
      tester,
      MeetingDetail(
        meeting: _meeting(MeetingStatus.recorded),
        segments: const [
          Segment(channel: 0, startMs: 0, endMs: 400, text: 'سلام'),
        ],
      ),
    );

    expect(_tabTexts(tester), ['متن جلسه', 'خروجی', 'گوینده‌ها']);
  });

  testWidgets('a processed meeting opens on the output tab', (tester) async {
    final meeting = _meeting(MeetingStatus.complete);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          meetingDetailProvider(meeting.id).overrideWith(
            (ref) async => MeetingDetail(
              meeting: meeting,
              segments: const [
                Segment(channel: 0, startMs: 0, endMs: 400, text: 'سلام'),
              ],
            ),
          ),
          connection.connectionControllerProvider.overrideWith(
            _DisconnectedConnection.new,
          ),
        ],
        child: _detailApp(meeting.id),
      ),
    );
    await tester.pumpAndSettle();

    expect(_tabTexts(tester), ['خروجی', 'متن جلسه', 'گوینده‌ها']);
    expect(
      find.text('برای ساخت خروجی وارد حساب شوید یا به سازمان متصل شوید.'),
      findsOneWidget,
    );
  });

  testWidgets(
    'a processed meeting shows the save button only on the transcript tab',
    (tester) async {
      final meeting = _meeting(MeetingStatus.complete);
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            meetingDetailProvider(meeting.id).overrideWith(
              (ref) async => MeetingDetail(
                meeting: meeting,
                segments: const [
                  Segment(channel: 0, startMs: 0, endMs: 400, text: 'سلام'),
                ],
              ),
            ),
            connection.connectionControllerProvider.overrideWith(
              _DisconnectedConnection.new,
            ),
          ],
          child: _detailApp(meeting.id),
        ),
      );
      await tester.pumpAndSettle();

      // The meeting opens on the output tab, so no transcript save status there.
      expect(find.text('ذخیره شد'), findsNothing);
      expect(find.text('ذخیره ویرایش'), findsNothing);

      await tester.tap(find.widgetWithText(Tab, 'متن جلسه'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byType(TextField).first, 'سلام دنیا');
      await tester.pumpAndSettle();
      expect(find.text('ذخیره ویرایش'), findsOneWidget);

      // Switching to another tab hides the button; the edit is not lost.
      await tester.tap(find.widgetWithText(Tab, 'خروجی'));
      await tester.pumpAndSettle();
      expect(find.text('ذخیره ویرایش'), findsNothing);

      await tester.tap(find.widgetWithText(Tab, 'متن جلسه'));
      await tester.pumpAndSettle();
      expect(find.text('ذخیره ویرایش'), findsOneWidget);
      expect(
        tester.widget<TextField>(find.byType(TextField).first).controller?.text,
        'سلام دنیا',
      );
    },
  );

  testWidgets('the edit notice floats above the save row and stays dismissed', (
    tester,
  ) async {
    final db = _SettingsDatabase();
    final meeting = _meeting(
      MeetingStatus.uploaded,
    ).copyWith(remoteMeetingId: 'remote-1');

    Future<void> open() async {
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            appDatabaseProvider.overrideWith((ref) async => db),
            meetingDetailProvider(meeting.id).overrideWith(
              (ref) async => MeetingDetail(
                meeting: meeting,
                segments: const [
                  Segment(channel: 0, startMs: 0, endMs: 400, text: 'سلام'),
                ],
              ),
            ),
          ],
          child: _detailApp(meeting.id),
        ),
      );
      await tester.pumpAndSettle();
    }

    await open();
    final notice = find.textContaining(
      'این متن پیش‌تر برای صداسنج ارسال شده است',
    );
    expect(notice, findsOneWidget);
    // It floats above the save row, not inside the text area.
    expect(
      tester.getCenter(notice).dy,
      lessThan(tester.getCenter(find.text('ذخیره شد')).dy),
    );

    await tester.tap(find.byTooltip('بستن'));
    await tester.pumpAndSettle();
    expect(notice, findsNothing);
    expect(db.settings['transcript_edit_notice_dismissed'], '1');

    // A later visit stays closed.
    await tester.pumpWidget(const SizedBox.shrink());
    await open();
    expect(notice, findsNothing);
    expect(find.text('ذخیره شد'), findsOneWidget);
  });

  testWidgets('no send icon while speakers are being identified', (
    tester,
  ) async {
    await _openDetail(
      settle: false,
      tester,
      MeetingDetail(
        meeting: _meeting(
          MeetingStatus.recorded,
        ).copyWith(sendText: false, speakersState: 'analyzing'),
        segments: const [
          Segment(channel: 0, startMs: 0, endMs: 400, text: 'سلام'),
        ],
      ),
    );
    await tester.tap(find.byTooltip('گزینه‌ها'));
    await tester.pump(const Duration(milliseconds: 400));
    final send = tester.widget<PopupMenuItem<String>>(
      find.widgetWithText(PopupMenuItem<String>, 'ارسال به صداسنج'),
    );
    expect(send.enabled, isFalse);
    expect(find.textContaining('در حال تحلیل گویندگان'), findsWidgets);
  });

  testWidgets('shows live speaker progress on the meeting card and tab', (
    tester,
  ) async {
    final meeting = _meeting(
      MeetingStatus.recorded,
    ).copyWith(speakersState: 'analyzing');
    final container = ProviderContainer(
      overrides: [
        meetingsProvider.overrideWith((ref) async => [meeting]),
        recorderControllerProvider.overrideWith(_IdleRecorder.new),
        meetingPreviewProvider(meeting.id).overrideWith((ref) async => ''),
        meetingDetailProvider(meeting.id).overrideWith(
          (ref) async => MeetingDetail(
            meeting: meeting,
            segments: const [
              Segment(channel: 0, startMs: 0, endMs: 400, text: 'سلام'),
            ],
          ),
        ),
        uploadQueueProvider.overrideWith(_IdleUploadController.new),
        modelsControllerProvider.overrideWith(_ReadyModels.new),
      ],
    );
    addTearDown(container.dispose);
    container.read(speakerProgressProvider.notifier).set(meeting.id, 42);
    await tester.pumpWidget(
      UncontrolledProviderScope(
        container: container,
        child: const MaterialApp(home: Scaffold(body: MeetingsScreen())),
      ),
    );
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));
    expect(find.textContaining('(۴۲٪)'), findsOneWidget);
    container.read(speakerProgressProvider.notifier).set(meeting.id, 73);
    await tester.pump();
    expect(find.textContaining('(۷۳٪)'), findsOneWidget);
    await tester.pumpWidget(
      UncontrolledProviderScope(
        container: container,
        child: _detailApp(meeting.id),
      ),
    );
    await tester.pump();
    await tester.tap(find.text('گوینده‌ها'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.textContaining('۷۳٪ انجام شده'), findsOneWidget);
  });

  testWidgets('failed meetings offer no audio transcription retry', (
    tester,
  ) async {
    final meeting = _meeting(MeetingStatus.failed);
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          meetingsProvider.overrideWith((ref) async => [meeting]),
          meetingPreviewProvider(meeting.id).overrideWith((ref) async => ''),
          uploadQueueProvider.overrideWith(_IdleUploadController.new),
          modelsControllerProvider.overrideWith(_ReadyModels.new),
        ],
        child: const MaterialApp(home: Scaffold(body: MeetingsScreen())),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.textContaining('پردازش ناموفق بود'), findsOneWidget);
    expect(find.text('تلاش مجدد'), findsNothing);
  });
}

class _SettingsDatabase implements AppDatabase {
  final settings = <String, String>{};

  @override
  Database get db => throw UnsupportedError('SQL is not needed in this test');

  @override
  Future<String?> getSetting(String key) async => settings[key];

  @override
  Future<void> setSetting(String key, String value) async {
    settings[key] = value;
  }

  @override
  Future<void> setSettings(Map<String, String> values) async {
    settings.addAll(values);
  }

  @override
  Future<void> deleteSetting(String key) async {
    settings.remove(key);
  }

  @override
  Future<void> wipeUserData() async {
    settings.clear();
  }
}

class _IdleUploadController extends UploadController {
  @override
  UploadState build() => const UploadState();
}

class _DisconnectedConnection extends connection.ConnectionController {
  @override
  Future<connection.ConnectionState> build() async =>
      const connection.ConnectionState();
}

List<String?> _tabTexts(WidgetTester tester) =>
    tester.widgetList<Tab>(find.byType(Tab)).map((tab) => tab.text).toList();

class _ReadyModels extends ModelsController {
  @override
  ModelsState build() => ModelsState(
    loading: false,
    items: [
      for (final spec in ModelCatalog.all)
        ModelItemState(spec: spec, installed: true, selected: true),
    ],
  );
}

Future<void> _openDetail(
  WidgetTester tester,
  MeetingDetail detail, {
  bool settle = true,
  bool enableSpeakers = false,
}) async {
  final db = _SettingsDatabase();
  if (enableSpeakers) db.settings[kSpeakerDiarizationSettingKey] = '1';
  final meeting = detail.meeting;
  await tester.pumpWidget(
    ProviderScope(
      overrides: [
        appDatabaseProvider.overrideWith((ref) async => db),
        meetingDetailProvider(meeting.id).overrideWith((ref) async => detail),
      ],
      child: _detailApp(meeting.id),
    ),
  );
  if (settle) {
    await tester.pumpAndSettle();
  } else {
    await tester.pump(const Duration(milliseconds: 300));
  }

  expect(find.byType(AudioWaveformPlayer), findsOneWidget);
  expect(find.text('تبدیل صوت به متن'), findsNothing);
  expect(find.byIcon(Icons.transcribe), findsNothing);
}

Widget _detailApp(String id) {
  final router = GoRouter(
    routes: [
      GoRoute(
        path: '/',
        builder: (_, _) => Directionality(
          textDirection: TextDirection.rtl,
          child: MeetingDetailScreen(meetingId: id),
        ),
      ),
    ],
  );
  addTearDown(router.dispose);
  return MaterialApp.router(routerConfig: router);
}

Meeting _meeting(MeetingStatus status, {String? identity}) => Meeting(
  id: 'meeting',
  title: 'جلسهٔ تیم',
  createdAt: DateTime(2026, 11, 4),
  duration: const Duration(seconds: 30),
  audioPath: '/meeting.wav',
  sampleRate: 16000,
  channels: 1,
  status: status,
  asrIdentity: identity,
);

class _IdleRecorder extends RecorderController {
  @override
  RecorderState build() => const RecorderState();
}
