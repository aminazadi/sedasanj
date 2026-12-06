import { useToast } from "@cbi/web-shared/components/Toast";
import { useTablePageSize, useTableOffset } from "../lib/useTablePagination";
import { ErrorBox, Pagination } from "./Widgets";
import { useSearchParams } from "react-router-dom";
import { useCallback, useEffect, useState } from "react";
import { request } from "../api";
import type { Page, WebhookDelivery, WebhookTestResult } from "../types";

export default function WebhookDeliveries({ webhookId, onClose }: { webhookId: string; onClose: () => void }) {
  const notify = useToast();
  const [limit] = useTablePageSize();
  const [offset, setOffset] = useTableOffset("delivery_offset");
  const [total, setTotal] = useState(0);
  const [params, setParams] = useSearchParams();
  const [items, setItems] = useState<WebhookDelivery[]>([]);
  const failedOnly = params.get("delivery_failed") === "true";
  const setFailedOnly = (value: boolean) => {
    const next = new URLSearchParams(params);
    if (value) next.set("delivery_failed", "true"); else next.delete("delivery_failed");
    next.delete("delivery_offset");
    setParams(next);
  };
  const [message, setMessage] = useState<string | null>(null);

  const load = useCallback(async () => {
    const data = await request<Page<WebhookDelivery>>(`/v1/webhooks/${webhookId}/deliveries?limit=${limit}&offset=${offset}${failedOnly ? "&failed_only=true" : ""}`);
    setItems(data.items);
    setTotal(data.total);
  }, [limit, offset, webhookId, failedOnly]);

  useEffect(() => {
    load().catch((error: Error) => setMessage(error.message));
  }, [load]);

  async function redeliver(delivery: WebhookDelivery): Promise<void> {
    setMessage(null);
    try {
      const result = await request<WebhookTestResult>(`/v1/webhooks/deliveries/${delivery.id}/redeliver`, { method: "POST" });
      notify(result.ok ? "ارسال دوبارهٔ وبهوک موفق بود." : result.delivery.error || "ارسال ناموفق بود. نشانی مقصد را بررسی کنید.", result.ok ? "success" : "error");
      await load();
    } catch (error) {
      notify((error as Error).message, "error");
    }
  }

  return (
    <div className="mb-3 rounded border border-slate-200 p-3">
      <div className="mb-2 flex flex-wrap items-center gap-3">
        <span className="font-medium">لاگ تحویل</span>
        <label className="flex items-center gap-1 text-sm">
          <input type="checkbox" checked={failedOnly} onChange={(event) => setFailedOnly(event.target.checked)} />
          فقط ناموفق
        </label>
        <button className="btn-ghost text-xs" onClick={onClose}>بستن</button>
      </div>
      <ErrorBox message={message} />
      <table className="table">
        <thead>
          <tr><th>زمان</th><th>رویداد</th><th>تلاش</th><th>وضعیت</th><th>تأخیر</th><th /></tr>
        </thead>
        <tbody>
          {items.map((delivery) => (
            <tr key={delivery.id}>
              <td>{new Date(delivery.created_at).toLocaleString("fa-IR")}</td>
              <td dir="ltr">{delivery.event}</td>
              <td>{delivery.attempt}</td>
              <td dir="ltr">{delivery.error ?? delivery.status_code ?? "—"}</td>
              <td dir="ltr">{delivery.latency_ms != null ? `${delivery.latency_ms} ms` : "—"}</td>
              <td><button className="btn-ghost text-xs" onClick={() => void redeliver(delivery)}>ارسال مجدد</button></td>
            </tr>
          ))}
        </tbody>
      </table>
      <Pagination page={Math.floor(offset / limit) + 1} total={total} hasPrevious={offset > 0} hasNext={offset + limit < total} onPrevious={() => setOffset(Math.max(0, offset - limit))} onNext={() => setOffset(offset + limit)} />
    </div>
  );
}
