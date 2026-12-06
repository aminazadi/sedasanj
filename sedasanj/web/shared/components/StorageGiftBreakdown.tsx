export interface StorageObservation {
  measured_at: string;
  gift_bytes: number;
  live_audio_bytes: number;
  pending_audio_cleanup_bytes: number;
  available_gift_bytes: number;
  over_gift_bytes: number;
}

const size = new Intl.NumberFormat("fa-IR", { maximumFractionDigits: 2 });
const units = ["بایت", "کیبی‌بایت", "مبی‌بایت", "گیبی‌بایت", "تبی‌بایت"];

function amount(bytes: number) {
  let unit = 0;
  while (bytes >= 1024 && unit < units.length - 1) {
    bytes /= 1024;
    unit += 1;
  }
  return `${size.format(bytes)} ${units[unit]}`;
}

export function StorageGiftBreakdown({ usage, className, timezone }: {
  usage: StorageObservation;
  className: string;
  timezone?: string;
}) {
  return <div className="space-y-2">
    <dl className={className} aria-label="فضای هدیهٔ صوت ابری">
      <div><dt>فضای هدیه</dt><dd>{amount(usage.gift_bytes)}</dd></div>
      <div><dt>صدای ثبت‌شده</dt><dd>{amount(usage.live_audio_bytes)}</dd></div>
      <div><dt>صدا در صف پاک‌سازی</dt><dd>{amount(usage.pending_audio_cleanup_bytes)}</dd></div>
      <div><dt>ماندهٔ فضای هدیه</dt><dd>{amount(usage.available_gift_bytes)}</dd></div>
      {usage.over_gift_bytes > 0 && <div><dt>مصرف بیشتر از هدیه</dt><dd>{amount(usage.over_gift_bytes)}</dd></div>}
    </dl>
    <p className="text-sm text-slate-500">
      گزارش مشاهده‌ای · <time dateTime={usage.measured_at}>{new Date(usage.measured_at).toLocaleString("fa-IR", { timeZone: timezone, dateStyle: "short", timeStyle: "short" })}</time>
    </p>
  </div>;
}
