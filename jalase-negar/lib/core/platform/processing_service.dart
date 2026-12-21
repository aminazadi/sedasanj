import 'dart:io';

import 'package:flutter_foreground_task/flutter_foreground_task.dart';

import 'recording_notice.dart';

/// Both tasks use one plugin service and one global plugin configuration.
/// Serialize ownership changes, including checks before stopping a service.
class ForegroundSlot {
  static Future<void> _tail = Future.value();
  static bool recording = false;
  static Future<T> run<T>(Future<T> Function() work) {
    final result = _tail.then((_) => work());
    _tail = result.then<void>((_) {}, onError: (Object _) {});
    return result;
  }
}

/// Keeps the app process alive while there is work that has to finish even
/// when the app is not on screen: sending meeting audio and text edits, and
/// analysing speakers.
///
/// Android runs a data-sync foreground service for it, so the system does not
/// freeze the Dart isolate when the screen turns off or the app moves to the
/// background. iOS has no equivalent for non-audio work: the system suspends
/// the app, and the stored queue resumes when it is opened again.
class ProcessingService {
  ProcessingService._();

  /// Marks which feature owns the single foreground service, so releasing
  /// the processing slot can never stop a recording.
  static const purposeKey = 'jn_foreground_purpose';

  @pragma('vm:entry-point')
  static void callback() {
    FlutterForegroundTask.setTaskHandler(_KeepAliveHandler());
  }

  /// Whether this platform can hold a processing service.
  static bool get supported => Platform.isAndroid;

  static Future<void> start() => ForegroundSlot.run(() async {
    if (ForegroundSlot.recording) return;
    if (!supported) return;
    if (await FlutterForegroundTask.isRunningService) return;
    FlutterForegroundTask.init(
      androidNotificationOptions: AndroidNotificationOptions(
        channelId: 'jalase_negar_processing',
        channelName: 'پردازش جلسه‌ها',
        channelDescription: 'تا پایان ارسال و تحلیل جلسه‌ها نمایش داده می‌شود.',
        onlyAlertOnce: true,
      ),
      iosNotificationOptions: const IOSNotificationOptions(
        showNotification: false,
        playSound: false,
      ),
      foregroundTaskOptions: ForegroundTaskOptions(
        eventAction: ForegroundTaskEventAction.nothing(),
        allowWakeLock: true,
        // The queued work lives in the UI isolate, which Android destroys
        // with the task. Keeping the service after a swipe would only leave a
        // notification with nothing behind it; the queue resumes on reopen.
        stopWithTask: true,
      ),
    );
    final result = await FlutterForegroundTask.startService(
      serviceId: 4202,
      serviceTypes: [ForegroundServiceTypes.dataSync],
      notificationIcon: waveIcon,
      notificationTitle: 'صداسنج  ·  پردازش جلسه‌ها',
      notificationText: 'ارسال و تحلیل جلسه‌ها در پس‌زمینه ادامه دارد',
      callback: callback,
    );
    // A recording may have taken the single service slot in between; never
    // claim its purpose.
    if (result is! ServiceRequestFailure) {
      await FlutterForegroundTask.saveData(
        key: purposeKey,
        value: 'processing',
      );
    }
  });

  static Future<void> stop() => ForegroundSlot.run(() async {
    if (ForegroundSlot.recording) return;
    if (!supported) return;
    if (!await FlutterForegroundTask.isRunningService) return;
    // Never stop the recording's microphone service.
    final purpose = await FlutterForegroundTask.getData<String>(
      key: purposeKey,
    );
    if (purpose == 'recording') return;
    await FlutterForegroundTask.stopService();
  });
}

class _KeepAliveHandler extends TaskHandler {
  @override
  Future<void> onStart(DateTime timestamp, TaskStarter starter) async {}

  @override
  void onRepeatEvent(DateTime timestamp) {}

  @override
  Future<void> onDestroy(DateTime timestamp, bool isTimeout) async {}
}
