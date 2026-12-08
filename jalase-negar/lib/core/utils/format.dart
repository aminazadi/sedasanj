import 'package:shamsi_date/shamsi_date.dart';

const List<String> _persianDigits = [
  '۰',
  '۱',
  '۲',
  '۳',
  '۴',
  '۵',
  '۶',
  '۷',
  '۸',
  '۹',
];

String toPersianDigits(String input) {
  final buffer = StringBuffer();
  for (final code in input.codeUnits) {
    if (code >= 0x30 && code <= 0x39) {
      buffer.write(_persianDigits[code - 0x30]);
    } else {
      buffer.writeCharCode(code);
    }
  }
  return buffer.toString();
}

String formatDuration(Duration d) {
  final h = d.inHours;
  final m = d.inMinutes % 60;
  final s = d.inSeconds % 60;
  String two(int v) => v.toString().padLeft(2, '0');
  final text = h > 0 ? '$h:${two(m)}:${two(s)}' : '${two(m)}:${two(s)}';
  return toPersianDigits(text);
}

String formatBytes(int bytes) {
  const gb = 1024 * 1024 * 1024;
  const mb = 1024 * 1024;
  final String text;
  if (bytes >= gb) {
    text = '${(bytes / gb).toStringAsFixed(1)} گیگابایت';
  } else if (bytes >= mb) {
    text = '${(bytes / mb).toStringAsFixed(0)} مگابایت';
  } else {
    text = '${(bytes / 1024).toStringAsFixed(0)} کیلوبایت';
  }
  return toPersianDigits(text);
}

String formatStorageAmount(int bytes, int capacity) {
  const gb = 1024 * 1024 * 1024;
  const mb = 1024 * 1024;
  final unit = capacity >= gb
      ? gb
      : capacity >= mb
      ? mb
      : 1024;
  final label = unit == gb
      ? 'گیگابایت'
      : unit == mb
      ? 'مگابایت'
      : 'کیلوبایت';
  final value = (bytes / unit)
      .toStringAsFixed(2)
      .replaceFirst(RegExp(r'\.?0+$'), '');
  return '${toPersianDigits(value)} $label';
}

/// The Gregorian years `shamsi_date` can convert. Outside this window its
/// constructor throws `DateException("Gregorian date is out of computable
/// range.")` instead of returning a date.
const int _minConvertibleYear = 560;
const int _maxConvertibleYear = 3798;

/// The Jalali form of [dateTime], or null when the package cannot compute it.
///
/// A `DateTime` is always a valid Gregorian date, so the only failure here is
/// the supported range: a far-future value that reaches the UI (for example a
/// perpetual plan's year-9999 term end) must degrade to plain text, never
/// throw while a widget builds.
Jalali? _jalaliOrNull(DateTime dateTime) {
  if (dateTime.year < _minConvertibleYear ||
      dateTime.year > _maxConvertibleYear) {
    return null;
  }
  return Jalali.fromDateTime(dateTime);
}

/// "2026/11/01" — the fallback for a date outside the Jalali-computable range,
/// so the reader still gets the real value instead of a blank or a crash.
String _gregorianDay(DateTime dateTime) {
  final month = dateTime.month.toString().padLeft(2, '0');
  final day = dateTime.day.toString().padLeft(2, '0');
  return '${dateTime.year}/$month/$day';
}

String formatJalaliDate(DateTime dateTime) {
  final time =
      '${dateTime.hour.toString().padLeft(2, '0')}:'
      '${dateTime.minute.toString().padLeft(2, '0')}';
  final j = _jalaliOrNull(dateTime);
  if (j == null) return toPersianDigits('${_gregorianDay(dateTime)} - $time');
  final f = j.formatter;
  return toPersianDigits('${f.d} ${f.mN} ${f.yyyy} - $time');
}

String formatJalaliDay(DateTime dateTime) {
  final j = _jalaliOrNull(dateTime);
  if (j == null) return toPersianDigits(_gregorianDay(dateTime));
  final f = j.formatter;
  return toPersianDigits('${f.d} ${f.mN} ${f.yyyy}');
}

String formatClock(DateTime dateTime) => toPersianDigits(
  '${dateTime.hour.toString().padLeft(2, '0')}:'
  '${dateTime.minute.toString().padLeft(2, '0')}',
);

/// "۲۸۰٬۰۰۰ تومان" — grouped thousands, Persian digits.
String formatToman(int toman) {
  final digits = toman.toString();
  final grouped = StringBuffer();
  for (var i = 0; i < digits.length; i++) {
    if (i > 0 && (digits.length - i) % 3 == 0) grouped.write('٬');
    grouped.write(digits[i]);
  }
  return '${toPersianDigits(grouped.toString())} تومان';
}

/// "۱٫۵" — at most one decimal, with the Persian decimal separator.
String formatHours(double hours) {
  final text = hours == hours.roundToDouble()
      ? hours.toStringAsFixed(0)
      : hours.toStringAsFixed(1);
  return toPersianDigits(text.replaceAll('.', '٫'));
}

/// Meetings recorded by older builds were titled with a Gregorian date
/// ("Meeting 2026/11/1"); show those as Jalali with Persian digits.
String displayMeetingTitle(String title) {
  final m = RegExp(r'^جلسه (\d{4})/(\d{1,2})/(\d{1,2})$').firstMatch(title);
  if (m != null) {
    final day = DateTime(int.parse(m[1]!), int.parse(m[2]!), int.parse(m[3]!));
    return 'جلسه ${formatJalaliDay(day)}';
  }
  return toPersianDigits(title);
}

/// Whole numbers with Persian digits and the thousands separator (`۱۲٬۳۴۵`).
String formatCount(int value) {
  final text = value.abs().toString();
  final buffer = StringBuffer();
  for (var i = 0; i < text.length; i++) {
    if (i > 0 && (text.length - i) % 3 == 0) buffer.write('٬');
    buffer.write(text[i]);
  }
  return toPersianDigits('${value < 0 ? '−' : ''}$buffer');
}

/// Section label for the meetings list: relative for the last week, then the
/// Jalali month.
String meetingGroupLabel(DateTime dateTime, DateTime now) {
  final day = DateTime.utc(dateTime.year, dateTime.month, dateTime.day);
  final today = DateTime.utc(now.year, now.month, now.day);
  final diff = today.difference(day).inDays;
  if (diff <= 0) return 'امروز';
  if (diff == 1) return 'دیروز';
  if (diff < 7) return 'این هفته';
  final j = _jalaliOrNull(dateTime);
  if (j == null) return toPersianDigits(_gregorianDay(dateTime));
  final f = j.formatter;
  return toPersianDigits('${f.mN} ${f.yyyy}');
}
