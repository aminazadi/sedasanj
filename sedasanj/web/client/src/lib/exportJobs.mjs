import { exportErrorMessage } from "./exportErrors.mjs";

const tehranDate = new Intl.DateTimeFormat("sv-SE", {
  timeZone: "Asia/Tehran", year: "numeric", month: "2-digit", day: "2-digit",
});

export function rangeValues({ range, from = "", to = "" }, now = Date.now()) {
  if (range === "custom") return { from, to };
  return { from: tehranDate.format(now - (Number(range) - 1) * 86_400_000), to: tehranDate.format(now) };
}

export const EXPORT_STATUS_LABELS = {
  queued: "در صف",
  running: "در حال آماده‌سازی",
  succeeded: "آماده دانلود",
  failed: "ناموفق",
  canceled: "لغوشده",
  expired: "منقضی",
};

export function statusLabel(status) {
  return EXPORT_STATUS_LABELS[status] ?? status;
}

export function isActive(job) {
  return job.status === "queued" || job.status === "running";
}

export function jobState(job) {
  if (job.status === "running" && !job.can_cancel) {
    return { label: "در انتظار لغو", cancelPending: true };
  }
  if (job.status === "queued" && job.error_code) {
    return { label: "در صف تلاش مجدد", hint: "تلاش قبلی ناموفق بود؛ سامانه خودکار دوباره تلاش می‌کند." };
  }
  if (job.status === "failed") {
    return { label: statusLabel(job.status), hint: exportErrorMessage(job.error_code) };
  }
  if (job.status === "expired" || (job.status === "succeeded" && !job.can_download)) {
    return { label: job.status === "expired" ? "منقضی" : "دانلود در دسترس نیست",
      hint: job.can_retry ? "برای ساخت دوبارهٔ فایل، «تلاش مجدد» را بزنید." : "خروجی جدید بسازید." };
  }
  return { label: statusLabel(job.status) };
}

/** Never show 100% before the artifact exists; a succeeded job is the only full bar. */
export function progressPercent(job) {
  if (job.status === "succeeded") return 100;
  if (!job.progress_total) return job.status === "running" ? 5 : 0;
  const percent = Math.round((job.progress_done / job.progress_total) * 100);
  return Math.max(0, Math.min(99, percent));
}

const UNITS = [
  [1024 ** 3, "GB"],
  [1024 ** 2, "MB"],
  [1024, "KB"],
];

export function formatBytes(bytes) {
  if (bytes === null || bytes === undefined || Number.isNaN(Number(bytes))) return "—";
  const value = Number(bytes);
  if (value < 1024) return `${value} B`;
  for (const [size, unit] of UNITS) {
    if (value >= size) {
      const amount = value / size;
      return `${amount >= 10 ? Math.round(amount) : amount.toFixed(1)} ${unit}`;
    }
  }
  return `${value} B`;
}

/** A short Persian hint for the retention column. Returns "" for missing dates. */
export function expiryLabel(expiresAt, now = new Date()) {
  if (!expiresAt) return "";
  const end = new Date(expiresAt);
  if (Number.isNaN(end.getTime())) return "";
  const remaining = end.getTime() - now.getTime();
  if (remaining <= 0) return "منقضی";
  const hours = Math.floor(remaining / 3_600_000);
  if (!hours) return "کمتر از یک ساعت";
  if (hours < 24) return `${hours} ساعت`;
  return `${Math.floor(hours / 24)} روز`;
}

export function downloadName(job, kind) {
  return job?.filename || `sedasanj-${kind}.zip`;
}

/** Null while the total size is unknown; otherwise a bounded whole-number percent. */
export function downloadPercent(loaded, total) {
  if (!total || total <= 0) return null;
  return Math.max(0, Math.min(100, Math.round((loaded / total) * 100)));
}
