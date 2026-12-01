import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/core/utils/format.dart';

void main() {
  // shamsi_date converts Gregorian years 560-3798 only; outside that window its
  // constructor throws. The free plan's perpetual term used to arrive as a
  // year-9999 date and took the account card down with it, so a value the
  // package cannot compute must fall back instead of throwing.

  test('a normal date still renders Jalali with Persian digits', () {
    expect(formatJalaliDay(DateTime(2026, 10, 1)), '۹ مهر ۱۴۰۵');
    expect(
      formatJalaliDate(DateTime(2026, 10, 1, 8, 5)),
      endsWith('۰۸:۰۵'),
    );
  });

  test('a date past the computable range falls back to Gregorian text', () {
    final day = DateTime.utc(9999, 12, 31, 12);
    expect(formatJalaliDay(day), '۹۹۹۹/۱۲/۳۱');
    expect(formatJalaliDate(day), contains('۹۹۹۹/۱۲/۳۱'));
    expect(formatJalaliDate(day), endsWith('۱۲:۰۰'));
  });

  test('a date before the computable range does not throw either', () {
    final day = DateTime(500, 1, 1);
    expect(() => formatJalaliDay(day), returnsNormally);
    expect(formatJalaliDay(day), '۵۰۰/۰۱/۰۱');
  });

  test('the group label falls back for an out-of-range date too', () {
    // Older than a week, so it reaches the Jalali month branch.
    expect(
      meetingGroupLabel(DateTime(500, 1, 1), DateTime(2026, 11, 4)),
      '۵۰۰/۰۱/۰۱',
    );
  });
}
