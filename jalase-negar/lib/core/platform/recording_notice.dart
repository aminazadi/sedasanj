import 'dart:ui';

import 'package:flutter_foreground_task/flutter_foreground_task.dart';

import '../utils/format.dart';

const waveIcon = NotificationIcon(
  metaDataName: 'sedasanj.wave',
  backgroundColor: Color(0xff563d5c),
);

/// Keep meeting titles, names and transcript text off the lock screen.
class RecordingNotice {
  const RecordingNotice(
    this.elapsed, {
    this.paused = false,
    this.interrupted = false,
  });
  final Duration elapsed;
  final bool paused;
  final bool interrupted;

  String get status => interrupted
      ? 'وقفه در ضبط'
      : paused
      ? 'مکث'
      : 'در حال ضبط';
  String get title =>
      'صداسنج  ·  $status  ·  \u2066${formatDuration(elapsed)}\u2069';
  String get text => 'برای بازگشت و ذخیرهٔ جلسه لمس کنید';
  List<NotificationButton> get buttons => [
    if (!interrupted)
      if (paused)
        const NotificationButton(id: 'resume', text: 'ادامهٔ ضبط')
      else
        const NotificationButton(id: 'pause', text: 'مکث'),
  ];
}
