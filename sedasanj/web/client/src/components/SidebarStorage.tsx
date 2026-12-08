import { Link } from "react-router-dom";
import { Icon } from "@iconify/react";
import arrowLeftIcon from "@iconify-icons/lucide/arrow-left";
import { formatStorageBytes, type StorageObservation } from "@cbi/web-shared/components/StorageGiftBreakdown";

export default function SidebarStorage({ usage, unavailable, collapsed, manage }: {
  usage?: StorageObservation;
  unavailable: boolean;
  collapsed: boolean;
  manage: boolean;
}) {
  if (!usage) {
    return unavailable && !collapsed ? <p className="px-3 py-2 text-xs text-white/85">گزارش فضای ابری در دسترس نیست.</p> : null;
  }
  const capacity = usage.gift_bytes + (usage.paid_bytes ?? 0);
  const remaining = usage.remaining_bytes ?? usage.available_gift_bytes;
  const availablePct = capacity > 0 ? Math.min(100, Math.round(100 * remaining / capacity)) : 0;
  const used = Math.max(0, capacity - remaining);
  const usedPct = capacity > 0 ? Math.min(100, Math.round(100 * used / capacity)) : 0;
  const full = remaining === 0;
  const low = availablePct <= 20;
  const label = full ? "فضای ابری پر است" : low ? "فضای ابری رو به اتمام است" : "فضای ابری";
  const amount = `${formatStorageBytes(remaining)} از ${formatStorageBytes(capacity)} باقی مانده`;
  const rotating = usage.rotation_enabled && usage.live_audio_bytes > 0 && usage.live_audio_bytes >= capacity;
  const warning = rotating ? "روتیشن از قدیمی‌ترین صوت‌های قابل حذف شروع می‌شود. تحلیل ادامه دارد."
    : usage.pending_audio_cleanup_bytes > 0 ? "بخشی از فضا در صف پاک‌سازی است. تحلیل ادامه دارد."
    : "تحلیل تماس‌ها و جلسات ادامه دارد.";
  const content = <section className={`shrink-0 border-t border-white/15 py-3 ${collapsed ? "px-2" : "px-4"}`} aria-label="فضای ابری سازمان" title={`${label} · ${amount}`}>
    <div className={`flex gap-1 ${collapsed ? "justify-center" : "items-center justify-between"}`}>
      {!collapsed && <span className={`text-xs font-medium ${low ? "text-amber-200" : "text-white"}`}>{label}</span>}
      <span className={`text-xs tabular-nums ${low ? "text-amber-200" : "text-white/85"}`}>{usedPct}٪</span>
    </div>
    <div role="progressbar" aria-label="ظرفیت مصرف‌شده" aria-valuemin={0} aria-valuemax={100} aria-valuenow={usedPct} aria-valuetext={`${formatStorageBytes(used)} از ${formatStorageBytes(capacity)} مصرف شده، ${amount}`} className="relative mt-2 h-1.5 overflow-hidden bg-white/25">
      <div className={`absolute inset-y-0 right-0 ${low ? "bg-amber-300" : "bg-white"}`} style={{ width: `${usedPct}%` }} />
    </div>
    {!collapsed && <div className="mt-1.5 flex items-center justify-between gap-2">
      <p className="text-xs text-white/85">{amount}</p>
      {manage && <span className="flex h-7 w-7 shrink-0 items-center justify-center text-white/85" aria-hidden="true">
        <Icon icon={arrowLeftIcon} className="h-4 w-4" aria-hidden="true" />
      </span>}
    </div>}
    {full && !collapsed && <p className="mt-1 text-xs text-amber-200">
      {warning}
    </p>}
  </section>;
  return manage ? <Link to="/account-settings?tab=data" aria-label={`مدیریت فضا، ${amount}`}
    className="block shrink-0 transition hover:bg-white/10 focus-visible:outline focus-visible:outline-2 focus-visible:outline-white">{content}</Link> : content;
}
