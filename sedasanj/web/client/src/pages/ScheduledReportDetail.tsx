import { useToast } from "@cbi/web-shared/components/Toast";
import { useCallback, useContext, useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { useResource } from "@cbi/web-shared/lib/useResource";
import { fmt, request } from "../api";
import ConfirmDialog from "../components/ConfirmDialog";
import DocumentActionIcon, { DOCUMENT_ACTION_CLASS } from "../components/DocumentActionIcon";
import DocumentEditor from "../components/DocumentEditor";
import { MobileHeaderActionsContext } from "../components/Layout";
import OverflowMenu from "../components/OverflowMenu";
import { ReportDocumentActions, ReportHeader, ReportSections, RunStatusBadge, TriggerBadge, reportPeriod } from "../components/ScheduledReportDocument";
import { ErrorBox, Loading } from "../components/Widgets";
import { reportArchiveUrl, reportDetailUrl, reportTabFromSearch, type ReportTab } from "../lib/scheduledReportNavigation.mjs";
import type { ReportDelivery, Run, RunDeliveries } from "../lib/scheduledReports";

const PLATFORM_LABELS: Record<string, string> = { telegram: "تلگرام", bale: "بله", rubika: "روبیکا", soroush: "سروش", eitaa: "ایتا" };
const DELIVERY_STATUS: Record<ReportDelivery["status"], [string, string]> = {
  pending: ["در انتظار", "border-slate-300 bg-slate-50 text-slate-600"],
  sending: ["در حال ارسال", "border-sky-300 bg-sky-50 text-sky-700"],
  sent: ["ارسال شد", "border-emerald-300 bg-emerald-50 text-emerald-700"],
  failed: ["ناموفق", "border-rose-300 bg-rose-50 text-rose-700"],
  skipped: ["رد شد", "border-amber-300 bg-amber-50 text-amber-700"],
};

export default function ScheduledReportDetail() {
  const { runId } = useParams<{ runId: string }>();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const tab = reportTabFromSearch(params);
  const report = useResource<Run>((signal) => request<Run>(`/v1/scheduled-reports/runs/${runId}`, { signal }), [runId]);
  const detail = report.data?.id === runId ? report.data : undefined;
  const [deliveries, setDeliveries] = useState<RunDeliveries | null>(null);
  const [retrying, setRetrying] = useState<string | null>(null);
  const [draft, setDraft] = useState<string | null>(null);
  const notify = useToast();
  const mobileHeaderActionsEl = useContext(MobileHeaderActionsContext);
  const [isMobile, setIsMobile] = useState(() => (typeof window !== "undefined" && typeof window.matchMedia === "function" ? window.matchMedia("(max-width: 1023px)").matches : false));
  useEffect(() => {
    if (typeof window === "undefined" || typeof window.matchMedia !== "function") return;
    const mq = window.matchMedia("(max-width: 1023px)");
    const handler = () => setIsMobile(mq.matches);
    mq.addEventListener("change", handler);
    return () => mq.removeEventListener("change", handler);
  }, []);
  const [editorReady, setEditorReady] = useState(tab === "report");
  const [busy, setBusy] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  useEffect(() => { setDraft(null); setEditorReady(tab === "report"); }, [runId]);
  useEffect(() => { if (tab === "report") setEditorReady(true); }, [tab]);
  const active = detail?.status === "queued" || detail?.status === "running";
  useEffect(() => {
    if (!active) return;
    const timer = window.setInterval(() => report.reload({ silent: true }), 10000);
    return () => window.clearInterval(timer);
  }, [active, report.reload]);
  const loadDeliveries = useCallback(async () => {
    try { setDeliveries(await request<RunDeliveries>(`/v1/scheduled-reports/runs/${runId}/deliveries`)); }
    catch { setDeliveries(null); } // the ledger is supplementary; never block the report on it
  }, [runId]);
  useEffect(() => { void loadDeliveries(); }, [loadDeliveries]);
  // A send that is still in flight finishes after the page loaded, so poll only while one is.
  const deliveryPending = deliveries?.items.some(item => item.status === "pending" || item.status === "sending") ?? false;
  useEffect(() => {
    if (!deliveryPending) return;
    const timer = window.setInterval(() => void loadDeliveries(), 10000);
    return () => window.clearInterval(timer);
  }, [deliveryPending, loadDeliveries]);
  async function retryDelivery(id: string) {
    setRetrying(id);
    try { await request(`/v1/scheduled-reports/runs/${runId}/deliveries/${id}/retry`, { method: "POST" }); notify("ارسال دوباره در صف قرار گرفت."); await loadDeliveries(); }
    catch (err) { notify((err as Error).message, "error"); }
    finally { setRetrying(null); }
  }

  function selectTab(value: ReportTab) {
    const next = new URLSearchParams(params);
    next.set("detail_tab", value);
    setParams(next, { replace: true });
  }

  async function reanalyze() {
    if (!detail) return;
    setBusy(true);
    try {
      const run = await request<Run>(`/v1/scheduled-reports/runs/${detail.id}/reanalyze`, { method: "POST", body: { idempotency_key: crypto.randomUUID() } });
      notify("تحلیل مجدد گزارش در صف قرار گرفت.");
      navigate(reportDetailUrl(run.id, params));
    } catch (err) { notify((err as Error).message, "error"); }
    finally { setBusy(false); }
  }
  async function remove() {
    if (!detail) return;
    setBusy(true);
    try {
      await request(`/v1/scheduled-reports/runs/${detail.id}`, { method: "DELETE" });
      notify("گزارش حذف شد.");
      navigate(reportArchiveUrl(params));
    } catch (err) { notify((err as Error).message, "error"); setConfirmDelete(false); }
    finally { setBusy(false); }
  }

  const back = <Link className={DOCUMENT_ACTION_CLASS} to={reportArchiveUrl(params)} aria-label="بازگشت به گزارش‌ها" title="بازگشت به گزارش‌ها"><DocumentActionIcon name="back" /></Link>;
  if (!detail && !report.error) return <Loading />;
  if (!detail) return <div className="space-y-4"><ErrorBox message={report.error} />{back}</div>;
  const period = reportPeriod(detail);
  const runActions = active ? null : <>
    <button type="button" className={DOCUMENT_ACTION_CLASS} aria-label="تحلیل مجدد" title="تحلیل مجدد" disabled={busy} onClick={() => void reanalyze()}><DocumentActionIcon name="rerun" busy={busy} /></button>
    <button type="button" className={DOCUMENT_ACTION_CLASS} aria-label="حذف گزارش" title="حذف گزارش" disabled={busy} onClick={() => setConfirmDelete(true)}><DocumentActionIcon name="delete" /></button>
  </>;
  const allActions = <>{back}{detail.status === "succeeded" && detail.content ? <ReportDocumentActions run={detail} content={draft ?? detail.content} period={period} /> : null}{runActions}</>;
  const mobileActions = isMobile && mobileHeaderActionsEl ? createPortal(
    <>
      {detail.status === "succeeded" && detail.content ? <ReportDocumentActions run={detail} content={draft ?? detail.content} period={period} /> : null}
      <OverflowMenu label="بیشتر" actions={[
        { label: "بازگشت به گزارش‌ها", onClick: () => navigate(reportArchiveUrl(params)), icon: <DocumentActionIcon name="back" /> },
        ...(active ? [] : [
          { label: "تحلیل مجدد", onClick: () => void reanalyze(), disabled: busy, icon: <DocumentActionIcon name="rerun" busy={busy} /> },
          { label: "حذف گزارش", onClick: () => setConfirmDelete(true), disabled: busy, icon: <DocumentActionIcon name="delete" /> },
        ]),
      ]} />
    </>,
    mobileHeaderActionsEl
  ) : null;
  return <div className="space-y-4" dir="rtl">
    {mobileActions}
    <ReportHeader report={detail} status={<RunStatusBadge run={detail} />} period={period}
      actions={isMobile ? null : allActions}
    />
    <ErrorBox message={report.error} />
    {detail.status !== "succeeded" ? <section className="card space-y-3" aria-label="وضعیت ساخت گزارش">
      <div className="flex flex-wrap items-center gap-2"><TriggerBadge trigger={detail.trigger} /><span className="text-sm">تلاش {fmt.int(detail.attempt_count)} از {fmt.int(detail.max_retries + 1)}</span>{detail.next_attempt_at ? <span className="text-sm">تلاش بعدی: {fmt.dateTime(detail.next_attempt_at)}</span> : null}</div>
      {detail.error_detail ? <p className="text-sm text-slate-700">{detail.error_detail}</p> : null}
      <p className="text-sm text-slate-500" role="status">{active ? "گزارش در حال آماده‌سازی است؛ نتیجه به‌صورت خودکار نمایش داده می‌شود." : "ساخت گزارش ناموفق یا ناتمام بود؛ با دکمهٔ «تحلیل مجدد» همین بازه دوباره بررسی می‌شود."}</p>
    </section> : null}
    <ReportSections report={detail} tab={tab} onTabChange={selectTab} timezone={period.timezone} active={active}
      editor={detail.content && detail.status === "succeeded" && editorReady ? <DocumentEditor
        key={detail.id} content={detail.content} expectedContent={detail.content}
        path={`/v1/scheduled-reports/runs/${detail.id}`} onDraftChange={setDraft}
        onSaved={() => { notify("گزارش ذخیره شد."); report.reload({ silent: true }); }}
      /> : undefined}
      sources={detail.sources.length ? <div className="flex flex-wrap gap-2">{detail.sources.map(source => <Link className="btn-ghost inline-flex h-9 items-center px-3 py-0 text-xs" key={source.call_id} to={`/calls/${source.call_id}`}>مشاهده تماس {source.call_id.slice(0, 8)}</Link>)}</div> : undefined}
    />
    {deliveries && (deliveries.config || deliveries.items.length) ? <section className="card space-y-3" aria-label="ارسال به پیام‌رسان">
      <h2 className="text-base font-bold text-[var(--color-primary)]">ارسال به پیام‌رسان</h2>
      {!deliveries.items.length ? <p className="text-sm text-slate-500">گزارش برای ارسال به پیام‌رسان تنظیم شده است؛ پس از پایان ساخت، وضعیت هر مقصد اینجا نمایش داده می‌شود.</p> : <div className="overflow-x-auto"><table className="table" dir="rtl">
        <thead><tr><th>مقصد</th><th>پیام‌رسان</th><th>قالب</th><th>وضعیت</th><th>تلاش</th><th /></tr></thead>
        <tbody>{deliveries.items.map(item => {
          const [label, tone] = DELIVERY_STATUS[item.status];
          const canRetry = item.status === "failed" || item.status === "skipped";
          return <tr key={item.id}>
            <td>{item.recipient_label || "—"}<small className="block text-xs text-slate-500"><bdi>{item.chat_id_masked}</bdi></small></td>
            <td>{PLATFORM_LABELS[item.platform] ?? item.platform}</td>
            <td>{item.format}</td>
            <td><span className={`badge border ${tone}`}>{label}</span>{item.error_detail ? <small className="mt-1 block max-w-xs whitespace-normal text-xs leading-5 text-slate-600">{item.error_detail}</small> : null}</td>
            <td>{fmt.int(item.attempts)}{item.next_attempt_at ? <small className="block text-xs text-slate-500">بعدی: {fmt.dateTime(item.next_attempt_at)}</small> : null}</td>
            <td>{canRetry ? <button type="button" className="btn-ghost h-9 px-3 py-0 text-xs" disabled={retrying === item.id} onClick={() => void retryDelivery(item.id)}>{retrying === item.id ? "…" : "ارسال مجدد"}</button> : null}</td>
          </tr>;
        })}</tbody>
      </table></div>}
    </section> : null}
    <ConfirmDialog open={confirmDelete} title="حذف گزارش" description={`گزارش «${detail.title || detail.name}» برای همیشه از آرشیو حذف می‌شود و قابل بازگشت نیست. تعریف زمان‌بندی و گزارش‌های دیگر حذف نمی‌شوند.`}
      confirmLabel="حذف گزارش" destructive busy={busy}
      onCancel={() => setConfirmDelete(false)} onConfirm={() => void remove()} />
  </div>;
}
