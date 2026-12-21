import 'package:flutter_foreground_task/flutter_foreground_task.dart';

import 'distribution.dart';
import 'recording_notice.dart';
import 'processing_service.dart';

/// Forward notification controls to the isolate that owns audio capture.
@pragma('vm:entry-point')
void recordingServiceCallback() {
  FlutterForegroundTask.setTaskHandler(_KeepAliveHandler());
}

class _KeepAliveHandler extends TaskHandler {
  @override
  Future<void> onStart(DateTime timestamp, TaskStarter starter) async {}

  @override
  void onRepeatEvent(DateTime timestamp) {}

  @override
  void onNotificationButtonPressed(String id) {
    FlutterForegroundTask.sendDataToMain(id);
  }

  @override
  Future<void> onDestroy(DateTime timestamp, bool isTimeout) async {}
}

/// Android foreground service (microphone type) held for the duration of a
/// recording; a no-op where the plugin has nothing to do.
class RecordingService {
  RecordingService._();

  static void _init() {
    FlutterForegroundTask.init(
      androidNotificationOptions: AndroidNotificationOptions(
        channelId: 'jalase_negar_recording',
        channelName: 'ضبط جلسه',
        channelDescription: 'این اعلان تا پایان ضبط جلسه نمایش داده می‌شود.',
        onlyAlertOnce: true,
        visibility: NotificationVisibility.VISIBILITY_PRIVATE,
      ),
      iosNotificationOptions: const IOSNotificationOptions(
        showNotification: false,
        playSound: false,
      ),
      foregroundTaskOptions: ForegroundTaskOptions(
        eventAction: ForegroundTaskEventAction.nothing(),
        allowWakeLock: true,
        // The microphone belongs to the UI engine. Do not leave a phantom
        // recording when Android destroys that engine on task removal.
        stopWithTask: true,
      ),
    );
  }

  static const _failure =
      'ضبط پس‌زمینه فعال نشد. برنامه را باز نگه دارید و مجوز میکروفون را بررسی کنید. (JN-REC-0008)';
  static void Function(Object)? _listener;
  static bool _connected = false;
  static bool _active = false;

  static Future<String?> start(void Function(Object) listener) async {
    if (!hasForegroundService) return null;
    try {
      return await ForegroundSlot.run(() async {
        _init();
        String? warning;
        if (ProcessingService.supported) {
          if (!_connected) {
            FlutterForegroundTask.initCommunicationPort();
            _connected = true;
          }
          if (await FlutterForegroundTask.checkNotificationPermission() !=
                  NotificationPermission.granted &&
              await FlutterForegroundTask.requestNotificationPermission() !=
                  NotificationPermission.granted) {
            warning =
                'برای دسترسی به کنترل ضبط، اعلان‌های صداسنج را در تنظیمات گوشی فعال کنید.';
          }
        }
        if (await FlutterForegroundTask.isRunningService) {
          await FlutterForegroundTask.stopService();
        }
        const notice = RecordingNotice(Duration.zero);
        final result = await FlutterForegroundTask.startService(
          serviceId: 4201,
          serviceTypes: [ForegroundServiceTypes.microphone],
          notificationTitle: notice.title,
          notificationText: notice.text,
          notificationIcon: waveIcon,
          notificationButtons: notice.buttons,
          callback: recordingServiceCallback,
        );
        if (result is ServiceRequestFailure) return _failure;
        ForegroundSlot.recording = true;
        if (ProcessingService.supported) {
          _active = true;
          _listener = listener;
          FlutterForegroundTask.addTaskDataCallback(listener);
        }
        await FlutterForegroundTask.saveData(
          key: ProcessingService.purposeKey,
          value: 'recording',
        );
        return warning;
      });
    } catch (_) {
      return _failure;
    }
  }

  static Future<void> update(RecordingNotice notice) async {
    if (!_active) return;
    await ForegroundSlot.run(() async {
      if (!_active || !ForegroundSlot.recording) return;
      await FlutterForegroundTask.updateService(
        notificationTitle: notice.title,
        notificationText: notice.text,
        notificationIcon: waveIcon,
        notificationButtons: notice.buttons,
      );
    });
  }

  static Future<void> stop() async {
    if (!hasForegroundService) return;
    _active = false;
    final listener = _listener;
    if (listener != null) {
      FlutterForegroundTask.removeTaskDataCallback(listener);
    }
    _listener = null;
    await ForegroundSlot.run(() async {
      if (!ForegroundSlot.recording) return;
      try {
        await FlutterForegroundTask.stopService();
      } finally {
        ForegroundSlot.recording = false;
      }
    });
  }
}
