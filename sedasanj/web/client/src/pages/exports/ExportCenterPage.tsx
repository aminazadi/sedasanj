import { useEffect, useState, type FormEvent } from "react";
import { downloadFile, query, request } from "../../api";
import { DateRangePicker } from "../../components/DateRangePicker";
import { PageHeader } from "../../components/PageHeader";
import { ErrorBox, Pagination } from "../../components/Widgets";
import { exportErrorMessage } from "../../lib/exportErrors.mjs";
import {
  downloadName,
  expiryLabel,
  formatBytes,
  isActive,
  progressPercent,
  statusLabel,
} from "../../lib/exportJobs.mjs";
import { useTablePageSize } from "../../lib/useTablePagination";

export type ExportKind = "calls" | "meetings" | "reports";

type Job = {
  id: string;
  kind: string;
  status: string;
  progress_done: number;
  progress_total: number;
  item_count: number;
  size_bytes: number | null;
  filename: string | null;
  error_code: string | null;
  error_detail: string | null;
  issues: Record<string, number>;
  can_download: boolean;
  can_cancel: boolean;
  can_retry: boolean;
  created_at: string;
  expires_at: string | null;
};

type JobList = { items: Job[]; total: number; page: number; page_size: number };
type Estimate = { items: number; bytes: number; truncated: boolean; max_items: number; max_bytes: number };

const META: Record<ExportKind, { title: string; description: string }> = {
  calls: {
    title: "خروجی تماس‌ها",
    description: "متادیتای تماس‌ها، متن گفتگو و فایل صوتی همه در یک باندل ZIP آماده می‌شود.",
  },
  meetings: {
    title: "خروجی جلسه‌نگار",
    description: "متن جلسه، صورت‌جلسه‌ها و اسناد (و در صورت انتخاب، فایل صوتی) در یک باندل ZIP.",
  },
  reports: {
    title: "خروجی گزارش‌ها",
    description: "گزارش‌های زمان‌بندی‌شدهٔ آماده را به‌صورت PDF، XLSX یا Markdown یک‌جا دانلود کنید.",
  },
};

const DOCUMENT_FORMATS = [
  { value: "md", label: "Markdown" },
  { value: "pdf", label: "PDF" },
  { value: "docx", label: "DOCX" },
];

const STATUS_TONE: Record<string, string> = {
  queued: "bg-slate-100 text-slate-600",
  running: "bg-sky-50 text-sky-700",
  succeeded: "bg-emerald-50 text-emerald-700",
  failed: "bg-rose-50 text-rose-700",
  canceled: "bg-amber-50 text-amber-700",
  expired: "bg-slate-100 text-slate-500",
};

function Checkbox({
  checked,
  onChange,
  label,
}: {
  checked: boolean;
  onChange: (value: boolean) => void;
  label: string;
}) {
  return (
    <label className="flex items-center gap-2 text-sm">
      <input type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)} />
      {label}
    </label>
  );
}

export default function ExportCenterPage({ kind }: { kind: ExportKind }) {
  const meta = META[kind];
  const [pageSize] = useTablePageSize();
  const [page, setPage] = useState(1);
  const [range, setRange] = useState("30");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [q, setQ] = useState("");
  const [number, setNumber] = useState("");
  const [direction, setDirection] = useState("");
  const [outputType, setOutputType] = useState("");
  const [reportId, setReportId] = useState("");
  const [format, setFormat] = useState("pdf");
  const [includeAudio, setIncludeAudio] = useState(false);
  const [includeTranscript, setIncludeTranscript] = useState(true);
  const [includeMinutes, setIncludeMinutes] = useState(true);
  const [includeDocuments, setIncludeDocuments] = useState(true);
  const [documentFormats, setDocumentFormats] = useState<string[]>(["md", "pdf"]);
  const [estimate, setEstimate] = useState<Estimate | null>(null);
  const [estimating, setEstimating] = useState(false);
  const [creating, setCreating] = useState(false);
  const [jobs, setJobs] = useState<JobList | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  function buildFilters(): Record<string, unknown> {
    const filters: Record<string, unknown> = {};
    if (from) filters.from = from;
    if (to) filters.to = to;
    if (q.trim()) filters.q = q.trim();
    if (kind === "calls") {
      if (number.trim()) filters.number = number.trim();
      if (direction) filters.direction = direction;
    }
    if (kind === "meetings") {
      if (outputType.trim()) filters.output_type = outputType.trim();
      filters.include_audio = includeAudio;
      filters.include_transcript = includeTranscript;
      filters.include_minutes = includeMinutes;
      filters.include_documents = includeDocuments;
      if (includeDocuments) filters.document_formats = documentFormats;
    }
    if (kind === "reports") {
      if (reportId.trim()) filters.report_id = reportId.trim();
      filters.format = format;
    }
    return filters;
  }

  useEffect(() => {
    let stopped = false;
    let pending = false;
    async function refresh() {
      if (pending) return;
      pending = true;
      try {
        const data = await request<JobList>(
          `/v1/exports${query({ kind, page, page_size: pageSize })}`,
        );
        if (!stopped) {
          setJobs(data);
          setLoadError(null);
        }
      } catch (cause) {
        if (!stopped) setLoadError((cause as Error).message);
      } finally {
        pending = false;
      }
    }
    void refresh();
    const timer = window.setInterval(() => {
      if (!document.hidden) void refresh();
    }, 4000);
    return () => {
      stopped = true;
      window.clearInterval(timer);
    };
  }, [kind, page, pageSize, reloadKey]);

  async function estimateSize() {
    setEstimating(true);
    setActionError(null);
    try {
      setEstimate(
        await request<Estimate>("/v1/exports/estimate", {
          method: "POST",
          body: { kind, filters: buildFilters(), options: {} },
        }),
      );
    } catch (cause) {
      setEstimate(null);
      setActionError(exportErrorMessage((cause as { code?: string }).code, (cause as Error).message));
    } finally {
      setEstimating(false);
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setCreating(true);
    setActionError(null);
    try {
      await request("/v1/exports", {
        method: "POST",
        body: {
          kind,
          filters: buildFilters(),
          options: {},
          idempotency_key: crypto.randomUUID(),
        },
      });
      setEstimate(null);
      setPage(1);
      setReloadKey((value) => value + 1);
    } catch (cause) {
      setActionError(exportErrorMessage((cause as { code?: string }).code, (cause as Error).message));
    } finally {
      setCreating(false);
    }
  }

  async function act(job: Job, action: "cancel" | "retry") {
    setActionError(null);
    try {
      await request(`/v1/exports/${job.id}/${action}`, { method: "POST" });
      setReloadKey((value) => value + 1);
    } catch (cause) {
      setActionError(exportErrorMessage((cause as { code?: string }).code, (cause as Error).message));
    }
  }

  async function remove(job: Job) {
    if (!window.confirm("این خروجی و فایل آماده‌شدهٔ آن حذف شود؟")) return;
    setActionError(null);
    try {
      await request(`/v1/exports/${job.id}`, { method: "DELETE" });
      setReloadKey((value) => value + 1);
    } catch (cause) {
      setActionError(exportErrorMessage((cause as { code?: string }).code, (cause as Error).message));
    }
  }

  async function download(job: Job) {
    setActionError(null);
    try {
      await downloadFile(`/v1/exports/${job.id}/download`, downloadName(job, kind));
    } catch (cause) {
      setActionError(exportErrorMessage((cause as { code?: string }).code, (cause as Error).message));
    }
  }

  const hasPrevious = page > 1;
  const hasNext = jobs ? page * pageSize < jobs.total : false;

  return (
    <div className="space-y-4" dir="rtl">
      <PageHeader title={meta.title} description={meta.description} />

      <form className="card space-y-4 p-5" onSubmit={submit}>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-sm font-bold">درخواست خروجی جدید</h2>
          <DateRangePicker
            range={range}
            from={from}
            to={to}
            onChange={(value) => {
              setRange(value.range);
              setFrom(value.from ?? "");
              setTo(value.to ?? "");
              setEstimate(null);
            }}
            compact
          />
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <label className="space-y-1 text-sm">
            <span>جستجو</span>
            <input className="input" value={q} onChange={(event) => setQ(event.target.value)} placeholder="عنوان یا متن" />
          </label>
          {kind === "calls" ? (
            <>
              <label className="space-y-1 text-sm">
                <span>شماره</span>
                <input className="input" value={number} onChange={(event) => setNumber(event.target.value)} placeholder="شماره تماس" />
              </label>
              <label className="space-y-1 text-sm">
                <span>جهت تماس</span>
                <select className="input" value={direction} onChange={(event) => setDirection(event.target.value)}>
                  <option value="">همه</option>
                  <option value="inbound">ورودی</option>
                  <option value="outbound">خروجی</option>
                </select>
              </label>
            </>
          ) : null}
          {kind === "meetings" ? (
            <label className="space-y-1 text-sm">
              <span>نوع خروجی جلسه</span>
              <input className="input" value={outputType} onChange={(event) => setOutputType(event.target.value)} placeholder="مثلاً counseling" />
            </label>
          ) : null}
          {kind === "reports" ? (
            <>
              <label className="space-y-1 text-sm">
                <span>شناسه گزارش</span>
                <input className="input" value={reportId} onChange={(event) => setReportId(event.target.value)} placeholder="اختیاری" />
              </label>
              <label className="space-y-1 text-sm">
                <span>فرمت</span>
                <select className="input" value={format} onChange={(event) => setFormat(event.target.value)}>
                  <option value="pdf">PDF</option>
                  <option value="xlsx">XLSX</option>
                  <option value="md">Markdown</option>
                </select>
              </label>
            </>
          ) : null}
        </div>

        {kind === "meetings" ? (
          <fieldset className="space-y-2">
            <legend className="text-sm font-bold">محتوای باندل</legend>
            <div className="flex flex-wrap gap-x-6 gap-y-2">
              <Checkbox checked={includeTranscript} onChange={setIncludeTranscript} label="متن جلسه" />
              <Checkbox checked={includeMinutes} onChange={setIncludeMinutes} label="صورت‌جلسه‌ها" />
              <Checkbox checked={includeDocuments} onChange={setIncludeDocuments} label="اسناد" />
              <Checkbox checked={includeAudio} onChange={setIncludeAudio} label="فایل صوتی (حجم زیاد)" />
            </div>
            {includeDocuments ? (
              <div className="flex flex-wrap gap-x-6 gap-y-2 pt-1">
                {DOCUMENT_FORMATS.map((item) => (
                  <Checkbox
                    key={item.value}
                    checked={documentFormats.includes(item.value)}
                    onChange={(checked) =>
                      setDocumentFormats((current) =>
                        checked ? [...new Set([...current, item.value])] : current.filter((value) => value !== item.value),
                      )
                    }
                    label={item.label}
                  />
                ))}
              </div>
            ) : null}
          </fieldset>
        ) : null}

        {estimate ? (
          <p className="rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-600">
            تخمین: {estimate.items.toLocaleString("fa-IR")} مورد · {formatBytes(estimate.bytes)}
            {estimate.truncated ? " · بیش از سقف مجاز، بازه را کوتاه‌تر کنید" : ""}
          </p>
        ) : null}
        <ErrorBox message={actionError} />

        <div className="flex flex-wrap gap-2">
          <button className="btn" type="submit" disabled={creating}>
            {creating ? "در حال ثبت…" : "ایجاد خروجی"}
          </button>
          <button className="btn-ghost" type="button" onClick={estimateSize} disabled={estimating}>
            {estimating ? "در حال تخمین…" : "تخمین حجم"}
          </button>
        </div>
      </form>

      <section className="card p-5">
        <h2 className="mb-3 text-sm font-bold">خروجی‌های من</h2>
        <ErrorBox message={loadError} />
        {jobs && jobs.items.length === 0 ? (
          <p className="py-6 text-center text-sm text-slate-500">هنوز خروجی‌ای ساخته نشده است.</p>
        ) : null}
        <div className="space-y-3">
          {jobs?.items.map((job) => (
            <article key={job.id} className="rounded-xl border border-slate-200 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-sm">
                  <span className={`rounded-full px-2 py-0.5 text-xs ${STATUS_TONE[job.status] ?? "bg-slate-100 text-slate-600"}`}>
                    {statusLabel(job.status)}
                  </span>
                  <span className="text-slate-500">{new Date(job.created_at).toLocaleString("fa-IR")}</span>
                </div>
                <div className="flex flex-wrap gap-2">
                  {job.can_download ? (
                    <button className="btn-ghost text-xs" type="button" onClick={() => void download(job)}>
                      دانلود
                    </button>
                  ) : null}
                  {job.can_cancel ? (
                    <button className="btn-ghost text-xs" type="button" onClick={() => void act(job, "cancel")}>
                      لغو
                    </button>
                  ) : null}
                  {job.can_retry ? (
                    <button className="btn-ghost text-xs" type="button" onClick={() => void act(job, "retry")}>
                      تلاش مجدد
                    </button>
                  ) : null}
                  {!isActive(job) ? (
                    <button className="btn-ghost text-xs" type="button" onClick={() => void remove(job)}>
                      حذف
                    </button>
                  ) : null}
                </div>
              </div>
              {job.status === "running" || job.status === "queued" ? (
                <div className="mt-2 space-y-1">
                  <div className="h-2 overflow-hidden rounded bg-slate-100">
                    <div className="h-2 rounded bg-brand-500 transition-all" style={{ width: `${progressPercent(job)}%` }} />
                  </div>
                  <p className="text-xs text-slate-500">
                    {job.progress_total
                      ? `${job.progress_done.toLocaleString("fa-IR")} از ${job.progress_total.toLocaleString("fa-IR")}`
                      : "در انتظار شروع"}
                  </p>
                </div>
              ) : null}
              <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
                {job.size_bytes !== null ? <span>حجم: {formatBytes(job.size_bytes)}</span> : null}
                {job.item_count ? <span>{job.item_count.toLocaleString("fa-IR")} مورد</span> : null}
                {job.expires_at ? <span>نگهداری: {expiryLabel(job.expires_at)}</span> : null}
                {Object.entries(job.issues ?? {}).map(([key, count]) => (
                  <span key={key} className="text-amber-700">
                    {key}: {count.toLocaleString("fa-IR")}
                  </span>
                ))}
              </div>
              {job.error_code ? (
                <p className="mt-2 text-xs text-rose-600">
                  {exportErrorMessage(job.error_code, job.error_detail ?? "")}
                </p>
              ) : null}
            </article>
          ))}
        </div>
        <Pagination
          page={page}
          hasPrevious={hasPrevious}
          hasNext={hasNext}
          total={jobs?.total}
          onPrevious={() => setPage((value) => Math.max(1, value - 1))}
          onNext={() => setPage((value) => value + 1)}
        />
      </section>
    </div>
  );
}
