export interface StorageObservation {
  measured_at: string;
  gift_bytes: number;
  live_audio_bytes: number;
  pending_audio_cleanup_bytes: number;
  available_gift_bytes: number;
  over_gift_bytes: number;
  mode?: "observe" | "enforce";
  paid_bytes?: number;
  reserved_bytes?: number;
  remaining_bytes?: number;
  over_capacity_bytes?: number;
  paid_until?: string | null;
  gift_effective_at?: string | null;
  pending_gift_bytes?: number | null;
  checkout_available?: boolean;
  rotation_enabled?: boolean;
}

const size = new Intl.NumberFormat("fa-IR", { maximumFractionDigits: 2 });
const units = ["بایت", "کیبی‌بایت", "مبی‌بایت", "گیبی‌بایت", "تبی‌بایت"];

export function formatStorageBytes(bytes: number) {
  let unit = 0;
  while (bytes >= 1024 && unit < units.length - 1) {
    bytes /= 1024;
    unit += 1;
  }
  return `${size.format(bytes)} ${units[unit]}`;
}

const amount = formatStorageBytes;

export function StorageGiftBreakdown({ usage, className, timezone }: {
  usage: StorageObservation;
  className: string;
  timezone?: string;
}) {
  const paid = usage.paid_bytes ?? 0;
  const over = usage.over_capacity_bytes ?? usage.over_gift_bytes;
  const date = (value: string) => new Date(value).toLocaleString("fa-IR", { timeZone: timezone, dateStyle: "short", timeStyle: "short" });
  return <div className="space-y-2">
    <dl className={className} aria-label="فضای هدیهٔ صوت ابری">
      <div><dt>فضای هدیه</dt><dd>{amount(usage.gift_bytes)}</dd></div>
      <div><dt>صدای ثبت‌شده</dt><dd>{amount(usage.live_audio_bytes)}</dd></div>
      <div><dt>صدا در صف پاک‌سازی</dt><dd>{amount(usage.pending_audio_cleanup_bytes)}</dd></div>
      {paid > 0 && <div><dt>فضای خریداری‌شده</dt><dd>{amount(paid)}</dd></div>}
      {(usage.reserved_bytes ?? 0) > 0 && <div><dt>فضای رزروشده</dt><dd>{amount(usage.reserved_bytes ?? 0)}</dd></div>}
      <div><dt>{paid > 0 ? "ماندهٔ ظرفیت" : "ماندهٔ فضای هدیه"}</dt><dd>{amount(usage.remaining_bytes ?? usage.available_gift_bytes)}</dd></div>
      {over > 0 && <div><dt>{paid > 0 ? "مصرف بیشتر از ظرفیت" : "مصرف بیشتر از هدیه"}</dt><dd>{amount(over)}</dd></div>}
    </dl>
    {usage.paid_until && <p className="text-sm">پایان پلن فضا <time dateTime={usage.paid_until}>{date(usage.paid_until)}</time></p>}
    {usage.gift_effective_at && usage.pending_gift_bytes != null && <p className="text-sm" role="status">
      هدیه از <time dateTime={usage.gift_effective_at}>{date(usage.gift_effective_at)}</time> به {amount(usage.pending_gift_bytes)} می‌رسد.
    </p>}
    <p className="text-sm text-slate-500">
      {usage.rotation_enabled ? "روتیشن فعال" : "گزارش فضای ابری"} · <time dateTime={usage.measured_at}>{date(usage.measured_at)}</time>
    </p>
  </div>;
}
