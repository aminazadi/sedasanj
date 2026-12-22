import { useEffect, useRef, useState } from "react";
import FormDialog from "../../components/FormDialog";
import ProcessingIndicator from "../../components/ProcessingIndicator";
import reportArt from "../../assets/scheduled-report.svg";
import { useAuth } from "../../auth";
import SearchSelect from "../../components/SearchSelect";
import { useJalaseMenu } from "../../lib/jalaseMenu";
import ToggleSwitch from "@cbi/web-shared/components/ToggleSwitch";
import { FilterSelect, useFilterBar, type FilterBarField } from "@cbi/web-shared/components/FilterBar";
import {
  downloadFile,
  fmt,
  INTENT_LABELS,
  MEETING_STATUS_LABELS,
  query,
  request,
  SENTIMENT_LABELS,
  STATUS_LABELS,
} from "../../api";
import { DateRangePicker } from "../../components/DateRangePicker";
import { PageHeader } from "../../components/PageHeader";
import { Empty, ErrorBox, Pagination } from "../../components/Widgets";
import { SkeletonTable } from "@cbi/web-shared/components/Skeleton";
import { exportErrorMessage } from "../../lib/exportErrors.mjs";
import {
  downloadName,
  downloadPercent,
  expiryLabel,
  formatBytes,
  isActive,
  jobState,
  progressPercent,
  rangeValues,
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

type FilterState = {
  q: string;
  number: string;
  direction: string;
  intent: string;
  sentiment: string;
  status: string;
  outputType: string;
};

type ReportRun = {
  id: string;
  title: string | null;
  name: string;
  created_at: string;
};

const EMPTY_FILTERS: FilterState = {
  q: "",
  number: "",
  direction: "",
  intent: "",
  sentiment: "",
  status: "",
  outputType: "",

};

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

const REPORT_FORMATS = [
  { value: "pdf", label: "PDF" },
  { value: "xlsx", label: "XLSX" },
  { value: "md", label: "Markdown" },
];

const JOB_COLUMNS = ["تاریخ درخواست", "وضعیت", "پیشرفت", "موارد", "حجم", "نگهداری", "عملیات"].map((label) => ({ label }));

const STATUS_BADGE: Record<string, string> = {
  queued: "badge-neutral",
  running: "badge-info",
  succeeded: "badge-success",
  failed: "badge-danger",
  canceled: "badge-warning",
  expired: "badge-neutral",
};

const ISSUE_LABELS: Record<string, string> = {
  no_audio: "بدون فایل صوتی",
  audio_missing: "فایل صوتی ناموجود",
  audio_expired: "فایل صوتی منقضی",
  audio_unreadable: "فایل صوتی ناخوانا",
};

type DateSelection = { range: string; from?: string; to?: string };

type DownloadState = {
  jobId: string;
  filename: string;
  loaded: number;
  total: number | null;
};

function actionMessage(cause: unknown) {
  return exportErrorMessage((cause as { code?: string })?.code, "درخواست انجام نشد؛ اتصال را بررسی کنید و دوباره تلاش کنید.");
}

export default function ExportCenterPage({ kind }: { kind: ExportKind }) {
  const meta = META[kind];
  const [pageSize] = useTablePageSize();
  const [page, setPage] = useState(1);
  const [dialogOpen, setDialogOpen] = useState(false);
  const { session } = useAuth();
  const menu = useJalaseMenu(kind === "meetings" && dialogOpen ? session?.tenantId : null);
  const [jobStatus, setJobStatus] = useState("");
  const [history, setHistory] = useState<DateSelection>({ range: "30" });
  const [source, setSource] = useState<DateSelection>({ range: "30" });
  const historySpan = rangeValues(history);
  const [filters, setFilters] = useState<FilterState>(EMPTY_FILTERS);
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
  const [notice, setNotice] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [busyJob, setBusyJob] = useState<string | null>(null);
  const [downloading, setDownloading] = useState<DownloadState | null>(null);
  const downloadAbort = useRef<AbortController | null>(null);
  const listUrl = `/v1/exports${query({ kind, page, page_size: pageSize, status: jobStatus, ...historySpan })}`;

  const span = rangeValues(source);
  const [selectedRuns, setSelectedRuns] = useState<ReportRun[]>([]);
  const [runs, setRuns] = useState<ReportRun[] | null>(null);
  const [offset, setOffset] = useState(0);
  const [searchFailed, setSearchFailed] = useState(false);

  useEffect(() => {
    if (!dialogOpen || kind !== "reports") return;
    let active = true;
    setRuns(null);
    setSearchFailed(false);
    const timer = window.setTimeout(async () => {
      try {
        const data = await request<ReportRun[]>(
          `/v1/exports/report-runs${query({ ...span, q: filters.q.trim(), offset })}`,
        );
        if (active) setRuns(data);
      } catch {
        if (active) setSearchFailed(true);
      }
    }, 250);
    return () => { active = false; window.clearTimeout(timer); };
  }, [dialogOpen, kind, span.from, span.to, filters.q, offset]);

  function toggleRun(run: ReportRun) {
    setEstimate(null);
    setSelectedRuns((current) => current.some(({ id }) => id === run.id)
      ? current.filter(({ id }) => id !== run.id)
      : [...current, run]);
  }

  function filterStatus(value: string) {
    setJobStatus(value);
    setPage(1);
  }

  function setFilter<K extends keyof FilterState>(key: K, value: FilterState[K]) {
    setFilters((current) => ({ ...current, [key]: value }));
    setEstimate(null);
  }

  function buildFilters(): Record<string, unknown> {
    const next: Record<string, unknown> = {};
    if (span.from) next.from = span.from;
    if (span.to) next.to = span.to;
    if (filters.q.trim() && (kind !== "reports" || !selectedRuns.length)) next.q = filters.q.trim();
    if (kind === "calls") {
      if (filters.number.trim()) next.number = fmt.latinDigits(filters.number.trim());
      if (filters.direction) next.direction = filters.direction;
      if (filters.intent) next.intent = filters.intent;
      if (filters.sentiment) next.sentiment = filters.sentiment;
      if (filters.status) next.status = filters.status;
      next.include_transcript = includeTranscript;
    }
    if (kind === "meetings") {
      if (filters.status) next.status = filters.status;
      if (filters.outputType.trim()) next.output_type = filters.outputType.trim();
      next.include_audio = includeAudio;
      next.include_transcript = includeTranscript;
      next.include_minutes = includeMinutes;
      next.include_documents = includeDocuments;
      if (includeDocuments) next.document_formats = documentFormats;
    }
    if (kind === "reports") {
      if (selectedRuns.length) next.run_ids = selectedRuns.map(({ id }) => id);
      next.format = format;
    }
    return next;
  }

  useEffect(() => {
    setEstimate(null);
  }, [includeAudio, includeDocuments, includeMinutes, includeTranscript, documentFormats]);

  useEffect(() => {
    setDialogOpen(false);
    setSelectedRuns([]);
    setOffset(0);
    setNotice(null);
    setActionError(null);
    setPage(1);
    setEstimate(null);
    setFilters(EMPTY_FILTERS);
  }, [kind]);

  useEffect(() => {
    setJobs(null);
    setLoadError(null);
  }, [listUrl]);

  useEffect(() => {
    let stopped = false;
    let pending = false;
    async function refresh() {
      if (pending) return;
      pending = true;
      try {
        const data = await request<JobList>(listUrl);
        if (!stopped) {
          if (!data.items.length && page > 1) {
            setPage(Math.max(1, Math.ceil(data.total / pageSize)));
            return;
          }
          setJobs(data);
          setLoadError(null);
        }
      } catch {
        if (!stopped) setLoadError("به‌روزرسانی فهرست ناموفق بود. اتصال را بررسی کنید و «تازه‌سازی» را بزنید.");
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
  }, [listUrl, page, pageSize, reloadKey]);

  async function estimateSize() {
    setEstimating(true);
    setActionError(null);
    setNotice(null);
    try {
      setEstimate(
        await request<Estimate>("/v1/exports/estimate", {
          method: "POST",
          body: { kind, filters: buildFilters() },
        }),
      );
    } catch (cause) {
      setEstimate(null);
      setActionError(actionMessage(cause));
    } finally {
      setEstimating(false);
    }
  }

  async function submit() {
    if (creating || cannotSubmit) return;
    setCreating(true);
    setActionError(null);
    setNotice(null);
    try {
      await request("/v1/exports", {
        method: "POST",
        body: { kind, filters: buildFilters(), idempotency_key: crypto.randomUUID() },
      });
      setEstimate(null);
      setDialogOpen(false);
      setNotice("درخواست ثبت شد. پس از آماده شدن، فایل را از جدول دانلود کنید.");
      setHistory({ range: "30" });
      filterStatus("");
      setReloadKey((value) => value + 1);
    } catch (cause) {
      setActionError(actionMessage(cause));
    } finally {
      setCreating(false);
    }
  }

  async function act(job: Job, action: "cancel" | "retry" | "delete") {
    if (action === "delete" && !window.confirm("این خروجی و فایل آماده‌شدهٔ آن حذف شود؟")) return;
    setBusyJob(job.id);
    setActionError(null);
    setNotice(null);
    try {
      const url = `/v1/exports/${job.id}`;
      const updated = action === "delete"
        ? await request<null>(url, { method: "DELETE" })
        : await request<Job>(`${url}/${action}`, { method: "POST" });
      if (action === "retry") setJobStatus("");
      setJobs((current) => current && ({
        ...current,
        items: current.items.flatMap((item) => item.id !== job.id ? [item] : updated ? [updated] : []),
      }));
      setNotice(action === "delete" ? "خروجی حذف شد." : action === "retry"
        ? "خروجی با همان فیلترها دوباره در صف قرار گرفت."
        : updated?.status === "running" ? "درخواست لغو ثبت شد." : "خروجی لغو شد.");
    } catch (cause) {
      setActionError(actionMessage(cause));
    } finally {
      setBusyJob(null);
      setReloadKey((value) => value + 1);
    }
  }

  async function download(job: Job) {
    if (downloading) return;
    setActionError(null);
    const controller = new AbortController();
    downloadAbort.current = controller;
    const filename = downloadName(job, kind);
    setDownloading({ jobId: job.id, filename, loaded: 0, total: job.size_bytes });
    try {
      await downloadFile(`/v1/exports/${job.id}/download`, filename, {
        signal: controller.signal,
        onProgress: (loaded, total) => setDownloading((current) =>
          current && current.jobId === job.id
            ? { ...current, loaded, total: total ?? current.total }
            : current),
      });
    } catch (cause) {
      if (!controller.signal.aborted) setActionError(actionMessage(cause));
    } finally {
      if (downloadAbort.current === controller) downloadAbort.current = null;
      setDownloading((current) => current?.jobId === job.id ? null : current);
    }
  }

  function cancelDownload() {
    downloadAbort.current?.abort();
    downloadAbort.current = null;
    setDownloading(null);
  }

  useEffect(() => () => downloadAbort.current?.abort(), []);

  function textField(id: keyof FilterState, label: string, placeholder: string, dir?: "ltr"): FilterBarField {
    return {
      id,
      label,
      active: Boolean(filters[id]),
      onRemove: () => setFilter(id, ""),
      control: (
        <input
          className="input"
          dir={dir}
          maxLength={id === "number" ? 40 : 200}
          value={filters[id]}
          onChange={(event) => setFilter(id, fmt.latinDigits(event.target.value))}
          placeholder={placeholder}
        />
      ),
    };
  }

  const filterFields: FilterBarField[] = [
    { ...textField("q", "جستجو", "عنوان یا متن"), pinned: true },
    ...(kind === "calls"
      ? [
          textField("number", "شماره تماس", "مثلاً 09121234567", "ltr"),
          {
            id: "direction",
            label: "جهت تماس",
            active: Boolean(filters.direction),
            onRemove: () => setFilter("direction", ""),
            control: (
              <FilterSelect
                value={filters.direction}
                onChange={(value) => setFilter("direction", value)}
                options={[
                  { value: "inbound", label: "ورودی" },
                  { value: "outbound", label: "خروجی" },
                  { value: "internal", label: "داخلی" },
                ]}
              />
            ),
          } satisfies FilterBarField,
          {
            id: "intent",
            label: "قصد تماس",
            active: Boolean(filters.intent),
            onRemove: () => setFilter("intent", ""),
            control: (
              <FilterSelect
                value={filters.intent}
                onChange={(value) => setFilter("intent", value)}
                options={Object.entries(INTENT_LABELS).map(([value, label]) => ({ value, label }))}
              />
            ),
          } satisfies FilterBarField,
          {
            id: "sentiment",
            label: "احساس",
            active: Boolean(filters.sentiment),
            onRemove: () => setFilter("sentiment", ""),
            control: (
              <FilterSelect
                value={filters.sentiment}
                onChange={(value) => setFilter("sentiment", value)}
                options={Object.entries(SENTIMENT_LABELS).map(([value, label]) => ({ value, label }))}
              />
            ),
          } satisfies FilterBarField,
          {
            id: "status",
            label: "وضعیت تماس",
            active: Boolean(filters.status),
            onRemove: () => setFilter("status", ""),
            control: (
              <FilterSelect
                value={filters.status}
                onChange={(value) => setFilter("status", value)}
                options={Object.entries(STATUS_LABELS).map(([value, label]) => ({ value, label }))}
              />
            ),
          } satisfies FilterBarField,
        ]
      : []),
    ...(kind === "meetings"
      ? [
          {
            id: "outputType",
            label: "نوع خروجی جلسه",
            active: Boolean(filters.outputType),
            onRemove: () => setFilter("outputType", ""),
            control: (
              <SearchSelect
                ariaLabel="نوع خروجی جلسه"
                emptyLabel="همه"
                searchPlaceholder="جستجوی نوع خروجی جلسه…"
                value={filters.outputType}
                onChange={(value) => setFilter("outputType", value)}
                options={(menu.data?.items ?? []).map(({ code, title, label }) => ({
                  value: code, label, keywords: `${title} ${code}`,
                }))}
                loading={menu.loading}
                error={menu.error}
                onRetry={() => menu.reload()}
              />
            ),
          } satisfies FilterBarField,
          {
            id: "status",
            label: "وضعیت جلسه",
            active: Boolean(filters.status),
            onRemove: () => setFilter("status", ""),
            control: (
              <FilterSelect
                value={filters.status}
                onChange={(value) => setFilter("status", value)}
                options={Object.entries(MEETING_STATUS_LABELS).map(([value, label]) => ({ value, label }))}
              />
            ),
          } satisfies FilterBarField,
        ]
      : []),
  ];

  const filterBar = useFilterBar({
    fields: [{
      id: "jobStatus",
      label: "وضعیت خروجی",
      active: Boolean(jobStatus),
      onRemove: () => filterStatus(""),
      control: (
        <FilterSelect
          value={jobStatus}
          onChange={filterStatus}
          options={Object.keys(STATUS_BADGE).map((value) => ({ value, label: statusLabel(value) }))}
        />
      ),
    }],
    hasActive: Boolean(jobStatus),
    onClear: () => filterStatus(""),
  });

  const noReportResults = kind === "reports" && !selectedRuns.length && !runs?.length;
  const missingFormat = kind === "meetings" && includeDocuments && !documentFormats.length;
  const cannotEstimate = estimating || noReportResults || missingFormat;
  const cannotSubmit = cannotEstimate || estimate?.items === 0 || Boolean(estimate?.truncated);
  const hasPrevious = page > 1;
  const hasNext = jobs ? page * pageSize < jobs.total : false;
  const downloadingPercent = downloading
    ? downloadPercent(downloading.loaded, downloading.total)
    : null;

  return (
    <div className="space-y-4">
      <PageHeader
        title={meta.title}
        description={meta.description}
        actions={
          <div className="flex flex-wrap items-end justify-end gap-3">
            {filterBar.toolbar}
            <DateRangePicker
              range={history.range}
              from={history.from ?? ""}
              to={history.to ?? ""}
              onChange={(value) => {
                setHistory(value);
                setPage(1);
              }}
              compact
            />
          </div>
        }
      />

      <section className="card grid items-center gap-6 border border-[var(--color-accent)] px-6 py-6 sm:grid-cols-[minmax(0,1fr)_auto]" style={{ background: "var(--color-canvas) radial-gradient(circle, rgb(var(--color-neutral-rgb) / calc(0.14 * var(--pattern-opacity))) 0 1px, transparent 1.15px) 0 0 / 7px 7px" }}>
        <div className="min-w-0 max-w-xl">
          <h2 className="text-base font-bold text-[var(--color-primary)]">ساخت خروجی جدید</h2>
          <p className="mt-2 text-sm leading-7 text-slate-500">بازه و محتوای فایل را انتخاب کنید. پس از آماده شدن، فایل را از جدول «خروجی‌های من» دانلود کنید.</p>
          <button type="button" className="btn mt-4 inline-flex min-h-[42px] items-center gap-2 px-5" aria-haspopup="dialog" onClick={() => {
            setActionError(null);
            setNotice(null);
            setDialogOpen(true);
          }}>
            <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14" /></svg>
            خروجی جدید
          </button>
        </div>
        <img className="art-illustration hidden h-36 w-auto max-w-full mix-blend-multiply sm:block" src={reportArt} alt="" />
      </section>

      <FormDialog
        open={dialogOpen}
        wide
        title={`درخواست ${meta.title}`}
        submitLabel="ایجاد خروجی"
        busy={creating}
        submitDisabled={cannotSubmit}
        secondaryAction={
          <button className="btn-ghost whitespace-nowrap" type="button" onClick={estimateSize} disabled={creating || cannotEstimate}>
            {estimating ? "در حال تخمین…" : "تخمین حجم"}
          </button>
        }
        error={actionError}
        onClose={() => { setDialogOpen(false); setActionError(null); setEstimate(null); }}
        onSubmit={submit}
      >
        <fieldset className="export-fields space-y-3" disabled={creating || estimating}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-sm font-bold">بازهٔ داده‌ها</span>
            <DateRangePicker
              range={source.range}
              from={source.from ?? ""}
              to={source.to ?? ""}
              onChange={(value) => {
                setSource(value);
                setEstimate(null);
                setOffset(0);
                setSelectedRuns([]);
              }}
              compact
            />
          </div>
          {kind === "reports" ? (
            <div className="space-y-2">
              <label>
                <span>انتخاب گزارش‌ها</span>
                <input type="search" className="input" placeholder="جستجو در عنوان یا نام گزارش…"
                  value={filters.q} maxLength={200}
                  onKeyDown={(event) => { if (event.key === "Enter") event.preventDefault(); }}
                  onChange={(event) => { setOffset(0); setFilter("q", fmt.latinDigits(event.target.value)); }} />
              </label>
              {selectedRuns.length > 0 && (
                <div className="flex flex-wrap gap-1">
                  {selectedRuns.map((run) => (
                    <button key={run.id} type="button" className="badge badge-neutral" onClick={() => toggleRun(run)}>
                      {run.title || run.name} · {fmt.dateTime(run.created_at)} ×
                    </button>
                  ))}
                </div>
              )}
              <div className="max-h-40 overflow-y-auto rounded-lg border border-slate-200" aria-live="polite">
                {searchFailed ? <div className="p-2 text-sm" role="alert">جستجو ناموفق بود. عبارت یا بازه را تغییر دهید و دوباره تلاش کنید.</div>
                  : !runs ? <div className="p-2 text-sm">در حال جستجو…</div>
                  : !runs.length ? <div className="p-2 text-sm">گزارشی پیدا نشد. عبارت یا بازه را تغییر دهید.</div>
                  : runs.slice(0, 20).map((run) => (
                    <label key={run.id} className="!flex cursor-pointer items-center px-3 py-2 hover:bg-selected">
                      <input type="checkbox" checked={selectedRuns.some(({ id }) => id === run.id)} onChange={() => toggleRun(run)} />
                      <span className="min-w-0 flex-1 truncate">{run.title || run.name}</span>
                      <span className="text-xs text-slate-500">{fmt.dateTime(run.created_at)}</span>
                    </label>
                  ))}
              </div>
              <div className="flex items-center gap-2 text-xs text-slate-500">
                <span className="me-auto">{selectedRuns.length ? `فقط ${fmt.int(selectedRuns.length)} گزارش انتخاب‌شده` : "بدون انتخاب، همهٔ نتایج جستجو در این بازه صادر می‌شوند."}</span>
                {offset > 0 && <button type="button" onClick={() => setOffset(offset - 20)}>قبلی</button>}
                {runs && runs.length > 20 && <button type="button" onClick={() => setOffset(offset + 20)}>بعدی</button>}
              </div>
            </div>
          ) : <>
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold">فیلترهای داده‌ها</h3>
            <button type="button" className="btn-ghost text-xs" disabled={!Object.values(filters).some(Boolean)} onClick={() => {
              setFilters(EMPTY_FILTERS);
              setEstimate(null);
            }}>پاک کردن فیلترها</button>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {filterFields.map((field) => (
              <label key={field.id}>
                <span>{field.label}</span>
                {field.control}
              </label>
            ))}
          </div>

          </>}
        <section className="space-y-2">
          {kind !== "reports" && <h3 className="text-sm font-bold">محتوای خروجی</h3>}
          {kind === "calls" ? (
            <div className="grid gap-3 rounded-xl border border-slate-200 bg-slate-50/60 p-4 sm:grid-cols-2">
              <ToggleSwitch
                checked={includeTranscript}
                onChange={setIncludeTranscript}
                label="متن گفتگو"
                labelClassName="text-sm"
              />
              <p className="text-xs text-slate-500 sm:col-span-2">
                فایل صوتی همهٔ تماس‌های انتخاب‌شده به‌همراه متادیتای آن‌ها در باندل قرار می‌گیرد.
              </p>
            </div>
          ) : null}
          {kind === "meetings" ? (
            <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50/60 p-4">
              <div className="grid gap-3 sm:grid-cols-2">
                <ToggleSwitch
                  checked={includeTranscript}
                  onChange={setIncludeTranscript}
                  label="متن جلسه"
                  labelClassName="text-sm"
                />
                <ToggleSwitch
                  checked={includeMinutes}
                  onChange={setIncludeMinutes}
                  label="صورت‌جلسه‌ها"
                  labelClassName="text-sm"
                />
                <ToggleSwitch
                  checked={includeDocuments}
                  onChange={setIncludeDocuments}
                  label="اسناد"
                  labelClassName="text-sm"
                />
                <ToggleSwitch
                  checked={includeAudio}
                  onChange={setIncludeAudio}
                  label="فایل صوتی (حجم زیاد)"
                  labelClassName="text-sm"
                />
              </div>
              {includeDocuments ? (
                <div className="grid gap-3 border-t border-slate-200 pt-3 sm:grid-cols-3">
                  {DOCUMENT_FORMATS.map((item) => (
                    <ToggleSwitch
                      key={item.value}
                      checked={documentFormats.includes(item.value)}
                      onChange={(checked) =>
                        setDocumentFormats((current) =>
                          checked
                            ? [...new Set([...current, item.value])]
                            : current.filter((value) => value !== item.value),
                        )
                      }
                      label={`اسناد ${item.label}`}
                      labelClassName="text-sm"
                    />
                  ))}
                </div>
              ) : null}
            </div>
          ) : null}
          {kind === "reports" ? (
            <div className="flex flex-wrap items-center justify-end gap-2">
              <span className="me-auto text-sm text-slate-600">قالب خروجی:</span>
              {REPORT_FORMATS.map((item) => (
                <button
                  key={item.value}
                  type="button"
                  className={format === item.value ? "btn h-9 px-3 py-0 text-xs" : "btn-ghost h-9 px-3 py-0 text-xs"}
                  aria-pressed={format === item.value}
                  onClick={() => {
                    setFormat(item.value);
                    setEstimate(null);
                  }}
                >
                  {item.label}
                </button>
              ))}
            </div>
          ) : null}
        </section>
        </fieldset>

        {missingFormat && <p role="alert" className="text-sm text-rose-700">حداقل یک قالب برای اسناد انتخاب کنید یا گزینهٔ «اسناد» را خاموش کنید.</p>}
        {estimate?.items === 0 ? <p role="status" className="text-sm">{exportErrorMessage("export_empty")}</p> : estimate ? (
          <div role="status" className="grid gap-3 rounded-xl border border-brand-100 bg-brand-50/40 p-4 text-sm sm:grid-cols-3">
            <div>
              <span className="block text-xs text-slate-500">تعداد موارد</span>
              <strong>{fmt.int(estimate.items)}</strong>
            </div>
            <div>
              <span className="block text-xs text-slate-500">حجم تقریبی</span>
              <strong>{formatBytes(estimate.bytes)}</strong>
            </div>
            <div className={estimate.truncated ? "text-amber-700" : "text-slate-500"}>
              {estimate.truncated
                ? "بیش از سقف مجاز؛ بازه یا فیلترها را محدودتر کنید."
                : `سقف هر خروجی ${formatBytes(estimate.max_bytes)} است.`}
            </div>
          </div>
        ) : null}

      </FormDialog>

      {filterBar.fields}
      {downloading && (
        <div className="fixed inset-0 z-[70] flex items-center justify-center bg-slate-950/50 p-4" role="presentation">
          <div
            className="w-full max-w-sm border border-[color:var(--line)] bg-canvas p-5 shadow-2xl"
            role="dialog"
            aria-modal="true"
            aria-labelledby="export-download-title"
            aria-describedby="export-download-description"
            dir="rtl"
          >
            <div className="flex items-start gap-3">
              <ProcessingIndicator size="lg" label="در حال آماده‌سازی فایل جهت دانلود" />
              <div className="min-w-0 flex-1">
                <h2 id="export-download-title" className="text-base font-bold text-[var(--color-primary)]">
                  در حال آماده‌سازی فایل جهت دانلود…
                </h2>
                <p id="export-download-description" className="mt-1 truncate text-xs text-slate-500" dir="ltr">
                  {downloading.filename}
                </p>
              </div>
            </div>
            <div className="mt-5">
              <div className="flex items-center justify-between gap-2 text-xs text-slate-500">
                <span>
                  {downloadingPercent === null ? "در حال دریافت…" : `${fmt.int(downloadingPercent)}٪`}
                </span>
                <span>
                  {downloading.total
                    ? `${formatBytes(downloading.loaded)} از ${formatBytes(downloading.total)}`
                    : formatBytes(downloading.loaded)}
                </span>
              </div>
              <div
                className="mt-2 h-1.5 overflow-hidden rounded-full bg-slate-100"
                role="progressbar"
                aria-label="پیشرفت آماده‌سازی فایل"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={downloadingPercent ?? undefined}
              >
                <div
                  className={`h-full rounded-full bg-[var(--color-primary)] ${
                    downloadingPercent === null ? "w-1/3 animate-pulse" : "transition-all"
                  }`}
                  style={downloadingPercent === null ? undefined : { width: `${downloadingPercent}%` }}
                />
              </div>
            </div>
            <div className="mt-5 flex justify-end">
              <button type="button" className="btn-ghost text-xs" onClick={cancelDownload}>
                انصراف
              </button>
            </div>
          </div>
        </div>
      )}
      {!dialogOpen && <ErrorBox message={actionError} />}
      {notice && <p role="status" className="rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-700">{notice}</p>}

      <section className="card overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-5 py-4">
          <h2 className="text-base font-bold">خروجی‌های من</h2>
          {!loadError && jobs?.items.some(isActive) && (
            <span role="status" className="text-xs text-slate-500">وضعیت هر ۴ ثانیه به‌روز می‌شود. با بستن صفحه پردازش ادامه دارد.</span>
          )}
          <button type="button" className="btn-ghost text-xs" onClick={() => setReloadKey((value) => value + 1)}>تازه‌سازی</button>
        </div>
        <ErrorBox message={loadError && jobs ? `${loadError} اطلاعات نمایش‌داده‌شده ممکن است قدیمی باشد.` : loadError} />
        <div className="overflow-x-auto">
          {!jobs ? (
            loadError ? null : <SkeletonTable columns={JOB_COLUMNS} rows={6} />
          ) : !jobs.items.length ? (
            loadError ? null : <Empty>{jobStatus
              ? "با این وضعیت خروجی‌ای پیدا نشد. فیلتر وضعیت را پاک کنید یا بازهٔ درخواست را تغییر دهید."
              : "در این بازه درخواستی ثبت نشده است. «خروجی جدید» را بزنید یا بازهٔ درخواست را تغییر دهید."}</Empty>
          ) : <table className="table">
            <thead>
              <tr>{JOB_COLUMNS.map(({ label }) => <th key={label}>{label}</th>)}</tr>
            </thead>
            <tbody>
              {jobs.items.map((job) => {
                const state = jobState(job);
                const running = job.status === "running" && !state.cancelPending;
                const showProgress = job.can_download || (running && job.progress_total > 0);
                return <tr key={job.id} aria-busy={busyJob === job.id}>
                  <td className="whitespace-nowrap text-sm">{fmt.dateTime(job.created_at)}</td>
                  <td>
                    <span className={`badge ${state.cancelPending ? "badge-warning" : STATUS_BADGE[job.status] ?? "badge-neutral"}`}>
                      {state.label}
                    </span>
                    {state.hint && <p className="mt-1 min-w-48 max-w-xs whitespace-normal text-xs leading-6 text-slate-600">{state.hint}</p>}
                  </td>
                  <td className="min-w-32">
                    {showProgress ? <>
                      <div className="flex items-center justify-between gap-2 text-xs text-slate-500">
                        <span>{fmt.int(progressPercent(job))}٪</span>
                        {job.progress_total > 0 && <span>{fmt.int(job.progress_done)} از {fmt.int(job.progress_total)}</span>}
                      </div>
                      <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-100">
                        <div
                          className="h-full rounded-full bg-[var(--color-primary)] transition-all"
                          style={{ width: `${progressPercent(job)}%` }}
                        />
                      </div>
                    </> : running ? "در حال پردازش…" : "—"}
                  </td>
                  <td className="text-sm">
                    {job.item_count ? fmt.int(job.item_count) : "—"}
                    {Object.keys(job.issues ?? {}).length ? (
                      <span className="mt-1 block text-xs text-amber-700">
                        {Object.entries(job.issues)
                          .map(([key, count]) => `${ISSUE_LABELS[key] ?? key}: ${fmt.int(count)}`)
                          .join(" · ")}
                      </span>
                    ) : null}
                  </td>
                  <td className="whitespace-nowrap text-sm">
                    {job.size_bytes !== null ? formatBytes(job.size_bytes) : "—"}
                  </td>
                  <td className="whitespace-nowrap text-xs text-slate-500">
                    {job.expires_at ? expiryLabel(job.expires_at) : "—"}
                  </td>
                  <td>
                    <fieldset disabled={busyJob !== null || Boolean(loadError) || Boolean(downloading)} className="flex flex-wrap gap-1">
                      {busyJob === job.id && <span role="status" className="text-xs">در حال ثبت…</span>}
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
                        <button className="btn-ghost text-xs" type="button" onClick={() => void act(job, "delete")}>
                          حذف
                        </button>
                      ) : null}
                    </fieldset>
                  </td>
                </tr>;
              })}
            </tbody>
          </table>}
          {jobs && <Pagination
            page={page}
            hasPrevious={hasPrevious}
            hasNext={hasNext}
            total={jobs.total}
            onPrevious={() => setPage((value) => Math.max(1, value - 1))}
            onNext={() => setPage((value) => value + 1)}
          />}
        </div>
      </section>
    </div>
  );
}
