import { useUrlParams } from "../lib/useUrlParams";
import { useTablePageSize, useTableOffset } from "../lib/useTablePagination";
import { useState } from "react";
import { fmt, formatJobError, request } from "../api";
import { Empty, ErrorBox, Pagination } from "../components/Widgets";
import type { Job, Page } from "../types";
import FilterBar, { FilterSelect } from "@cbi/web-shared/components/FilterBar";
import { SkeletonTable, type SkeletonColumn } from "@cbi/web-shared/components/Skeleton";
import { useResource } from "@cbi/web-shared/lib/useResource";

type Operations = {job_counts:Record<string,number>;outbox_total:number;outbox_pending:Array<{id:string;queue_name:string;function_name:string;attempts:number;wait_seconds:number;last_error:string|null}>};

const COLUMNS: SkeletonColumn[] = [
  { label: "نوع", width: "3rem" },
  { label: "تماس", width: "10rem", dir: "ltr", cellClassName: "max-w-[16rem] truncate" },
  { label: "تلاش", width: "1.5rem" },
  { label: "اجرا پس از", width: "8.5rem" },
  { label: "سن در صف", width: "4.5rem" },
  { label: "خطا", width: "12rem", cellClassName: "max-w-md whitespace-normal" },
  { label: null, width: "5.5rem", height: "1.875rem" },
];

const KINDS = ["", "asr", "emotion", "llm", "correction", "notify"];
const KIND_LABELS: Record<string, string> = {
  asr: "پیاده‌سازی صوت",
  emotion: "تحلیل لحن",
  llm: "تحلیل متن",
  correction: "تصحیح متن",
  notify: "اعلان",
};
const STATUS_LABELS: Record<string, string> = {
  failed_retryable: "خطای موقت",
  failed_terminal: "خطای نهایی",
  queued: "در صف",
  running: "در اجرا",
  succeeded: "موفق",
};
const BULK_REQUEUE_STATUSES = new Set(["failed_retryable", "failed_terminal", "queued"]);
const DEFAULT_STATUS = "failed_retryable";

type RequeueBulkResult = {
  matched: number;
  requeued: string[];
  skipped: Array<{ job_id: string; reason: string }>;
  errors: Array<{ job_id: string; reason: string }>;
  dispatched: number;
};

export default function Jobs() {
  const [limit] = useTablePageSize();
  const [offset, setOffset] = useTableOffset("offset");
  const [outboxOffset, setOutboxOffset] = useTableOffset("outbox_offset");
  const [filters, setFilters] = useUrlParams({ kind: "", status: DEFAULT_STATUS, offset: "0" });
  const kind = filters.kind;
  const status = filters.status;
  const setKind = (value: string) => setFilters({ kind: value, offset: "0" });
  const setStatus = (value: string) => setFilters({ status: value, offset: "0" });
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [reconciling, setReconciling] = useState(false);
  const [requeuingBulk, setRequeuingBulk] = useState(false);
  const jobsData = useResource<{ page: Page<Job>; operations: Operations }>(async (signal) => {
    const params = new URLSearchParams({ status, limit: String(limit), offset: String(offset) });
    if (kind) params.set("kind", kind);
    const [page, operations] = await Promise.all([
      request<Page<Job>>(`/v1/admin/jobs?${params.toString()}`, { signal }),
      request<Operations>(`/v1/admin/operations?offset=${outboxOffset}&limit=${limit}`, { signal }),
    ]);
    return { page, operations };
  }, [limit, kind, offset, outboxOffset, status]);
  const reload = async () => jobsData.reload();
  const page = jobsData.data?.page ?? null;
  const operations = jobsData.data?.operations ?? null;
  const jobs = page?.items ?? null;

  async function requeue(jobId: string) {
    try {
      await request(`/v1/admin/jobs/${jobId}/requeue`, { method: "POST" });
      jobsData.reload();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  async function requeueBulk() {
    const statusLabel = STATUS_LABELS[status] ?? status;
    const kindLabel = kind ? KIND_LABELS[kind] ?? kind : "همه انواع";
    const scope = kind ? `از نوع «${kindLabel}» و ` : "";
    if (!window.confirm(`همه کارهای «${statusLabel}» ${scope}دوباره در صف قرار بگیرند؟ قدیمی‌ترین‌ها اول و حداکثر ۲۰۰ کار اعمال می‌شود.`)) return;
    setRequeuingBulk(true);
    setError(null);
    try {
      const body: Record<string, unknown> = { status, limit: 200 };
      if (kind) body.kind = kind;
      const result = await request<RequeueBulkResult>("/v1/admin/jobs/requeue-bulk", { method: "POST", body });
      const parts = [`${fmt.int(result.requeued.length)} کار دوباره در صف قرار گرفت`];
      if (result.skipped.length) parts.push(`${fmt.int(result.skipped.length)} کار رد شد`);
      if (result.errors.length) parts.push(`${fmt.int(result.errors.length)} خطا در آماده‌سازی`);
      setNotice(`اجرای مجدد گروهی: ${parts.join("، ")}.`);
      jobsData.reload();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setRequeuingBulk(false);
    }
  }

  async function reconcileStuck() {
    setReconciling(true);
    setError(null);
    try {
      const result = await request<{ requeued: number }>("/v1/admin/operations/reconcile", { method: "POST" });
      setNotice(`بازیابی انجام شد؛ ${fmt.int(result.requeued)} کار دوباره در صف قرار گرفت.`);
      jobsData.reload();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setReconciling(false);
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">عملیات پردازش</h1>
      <ErrorBox message={jobsData.error ?? error} />
      {notice ? <p className="text-sm text-emerald-700" role="status">{notice}</p> : null}
      <FilterBar
        hasActive={Boolean(kind) || status !== DEFAULT_STATUS}
        onClear={() => { setFilters({ kind: "", status: DEFAULT_STATUS, offset: "0" }); }}
        actions={<div className="flex gap-2">{BULK_REQUEUE_STATUSES.has(status) ? <button type="button" className="btn min-h-[42px]" disabled={requeuingBulk || jobsData.loading || !page?.total} onClick={() => void requeueBulk()}>{requeuingBulk ? "در حال اجرای مجدد گروهی…" : "اجرای مجدد گروهی"}</button> : null}<button type="button" className="btn min-h-[42px]" disabled={reconciling} onClick={() => void reconcileStuck()}>{reconciling ? "در حال بازیابی…" : "بازیابی تماس‌های گیرکرده"}</button><button type="button" className="btn min-h-[42px]" onClick={() => void reload()}>بازخوانی</button></div>}
        fields={[
          { id: "status", label: "وضعیت", pinned: true, active: status !== DEFAULT_STATUS, onRemove: () => { setStatus(DEFAULT_STATUS); }, control: <FilterSelect allLabel={null} value={status} onChange={(value) => { setStatus(value); }} options={Object.entries(STATUS_LABELS).map(([value, label]) => ({ value, label }))} /> },
          { id: "kind", label: "نوع کار", active: Boolean(kind), onRemove: () => { setKind(""); }, control: <FilterSelect value={kind} onChange={(value) => { setKind(value); }} options={KINDS.filter(Boolean).map((item) => ({ value: item, label: KIND_LABELS[item] ?? item }))} /> },
        ]}
      />

      <div className="card">
        {jobsData.loading ? (
          <SkeletonTable columns={COLUMNS} rows={jobs?.length ? Math.min(jobs.length, limit) : 8} />
        ) : !jobs || jobs.length === 0 ? (
          <Empty>کاری با این وضعیت پیدا نشد. برای دیدن کارهای دیگر، فیلتر وضعیت را تغییر دهید.</Empty>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>نوع</th>
                <th>تماس</th>
                <th>تلاش</th>
                <th>اجرا پس از</th>
                <th>سن در صف</th>
                <th>خطا</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {jobs.map((job) => (
                <tr key={job.id}>
                  <td>{KIND_LABELS[job.kind] ?? job.kind}</td>
                  <td className="max-w-[16rem] truncate">
                    <span dir="ltr">{fmt.digits(job.call_id)}</span>
                    {job.tenant_status && job.tenant_status !== "active" ? (
                      <span
                        dir="rtl"
                        className="ms-1 whitespace-nowrap rounded bg-rose-100 px-1 align-middle text-[10px] font-medium text-rose-700"
                        title="وضعیت این تنانت فعال نیست؛ کارهایش تا فعال‌شدن تنانت پردازش نمی‌شوند"
                      >
                        تنانت معلق
                      </span>
                    ) : null}
                  </td>
                  <td>{fmt.int(job.attempt)}</td>
                  <td>{fmt.dateTime(job.run_after)}</td>
                  <td className="whitespace-nowrap text-xs">
                    {job.queued_age_hours ? `${fmt.int(job.queued_age_hours)} ساعت` : "—"}
                  </td>
                  <td
                    className="max-w-md whitespace-normal text-rose-700"
                    title={job.error_detail ?? undefined}
                  >
                    {formatJobError(job.error_code, job.error_detail)}
                  </td>
                  <td>
                    <button className="btn-ghost text-xs" onClick={() => void requeue(job.id)}>
                      اجرای مجدد
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      {page ? <Pagination offset={offset} limit={limit} total={page.total} onChange={setOffset} /> : null}
      {operations ? <div className="card overflow-x-auto"><h2 className="mb-3 font-bold">درخواست‌های در انتظار ارسال به صف</h2>{operations.outbox_pending.length===0?<Empty>درخواستی در انتظار ارسال نیست.</Empty>:<table className="table"><thead><tr><th>صف</th><th>تابع</th><th>تلاش</th><th>انتظار</th><th>آخرین خطا</th></tr></thead><tbody>{operations.outbox_pending.map(item=><tr key={item.id}><td>{item.queue_name}</td><td dir="ltr">{item.function_name}</td><td>{fmt.int(item.attempts)}</td><td>{fmt.int(item.wait_seconds)} ثانیه</td><td className="max-w-md whitespace-normal text-xs text-rose-700">{item.last_error??'—'}</td></tr>)}</tbody></table>}<Pagination offset={outboxOffset} limit={limit} total={operations.outbox_total} onChange={setOutboxOffset}/></div>:null}
    </div>
  );
}
