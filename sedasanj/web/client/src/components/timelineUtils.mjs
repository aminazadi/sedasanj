export function orderProcessingEvents(events) {
  return [...events].sort((a, b) => {
    const first = Date.parse(a.created_at);
    const second = Date.parse(b.created_at);
    return Number.isFinite(first) && Number.isFinite(second) ? first - second : 0;
  });
}

export function processingEventState(event) {
  if (event.level === "error" || event.status === "failed_terminal" || event.status === "failed") return { label: "ناموفق", tone: "error" };
  if (event.level === "warning" || event.status === "failed_retryable") return { label: "خطا؛ تلاش مجدد", tone: "warning" };
  if (event.status === "canceled") return { label: "لغو شد", tone: "pending" };
  if (event.level === "success" || ["received", "reserved", "stored", "transcribed", "analyzed", "billed", "notified", "succeeded", "complete", "completed"].includes(event.status)) return { label: "انجام شد", tone: "success" };
  if (event.status === "queued") return { label: "در صف", tone: "pending" };
  return { label: "در حال انجام", tone: "active" };
}
