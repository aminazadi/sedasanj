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
  const hours = Math.round((end.getTime() - now.getTime()) / 3_600_000);
  if (hours <= 0) return "منقضی";
  if (hours < 24) return `${hours} ساعت`;
  return `${Math.floor(hours / 24)} روز`;
}

export function downloadName(job, kind) {
  return job?.filename || `sedasanj-${kind}.zip`;
}
