import { useEffect, useState, type FormEvent } from "react";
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

type FilterState = {
  q: string;
  number: string;
  direction: string;
  intent: string;
  sentiment: string;
  status: string;
  outputType: string;
  reportId: string;
};

const EMPTY_FILTERS: FilterState = {
  q: "",
  number: "",
  direction: "",
  intent: "",
  sentiment: "",
  status: "",
  outputType: "",
  reportId: "",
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

const TEHRAN_DATE = new Intl.DateTimeFormat("en-CA", {
  timeZone: "Asia/Tehran",
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
});

function isoToday(): string {
  return TEHRAN_DATE.format(new Date());
}

function isoDaysAgo(days: number): string {
  return TEHRAN_DATE.format(new Date(Date.now() - days * 86_400_000));
}

/** The range picker keeps presets as a number of days; the API needs real dates. */
function rangeValues(range: string, from: string, to: string): { from: string; to: string } {
  if (range === "custom") return { from, to };
  return { from: isoDaysAgo(Number(range) - 1), to: isoToday() };
}

export default function ExportCenterPage({ kind }: { kind: ExportKind }) {
  const meta = META[kind];
  const [pageSize] = useTablePageSize();
  const [page, setPage] = useState(1);
  const [range, setRange] = useState("30");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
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

  const span = rangeValues(range, from, to);

  function setFilter<K extends keyof FilterState>(key: K, value: FilterState[K]) {
    setFilters((current) => ({ ...current, [key]: value }));
    setEstimate(null);
  }

  function buildFilters(): Record<string, unknown> {
    const next: Record<string, unknown> = {};
    if (span.from) next.from = span.from;
    if (span.to) next.to = span.to;
    if (filters.q.trim()) next.q = filters.q.trim();
    if (kind === "calls") {
      if (filters.number.trim()) next.number = filters.number.trim();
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
      if (filters.reportId.trim()) next.report_id = filters.reportId.trim();
      next.format = format;
    }
    return next;
  }

  useEffect(() => {
    setPage(1);
    setJobs(null);
    setLoadError(null);
    setEstimate(null);
    setFilters(EMPTY_FILTERS);
  }, [kind]);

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
          if (!data.items.length && page > 1) {
            setPage(Math.max(1, Math.ceil(data.total / pageSize)));
            return;
          }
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
      setActionError(exportErrorMessage((cause as { code?: string }).code, (cause as Error).message));
    } finally {
      setEstimating(false);
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setCreating(true);
    setActionError(null);
    setNotice(null);
    try {
      await request("/v1/exports", {
        method: "POST",
        body: { kind, filters: buildFilters(), idempotency_key: crypto.randomUUID() },
      });
      setEstimate(null);
      setNotice("خروجی در صف قرار گرفت و پس از آماده‌شدن در فهرست پایین قابل دانلود است.");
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
    setNotice(null);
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
    setNotice(null);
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
          value={filters[id]}
          onChange={(event) => setFilter(id, event.target.value)}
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
          textField("outputType", "نوع خروجی جلسه", "مثلاً counseling"),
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
    ...(kind === "reports" ? [textField("reportId", "شناسه گزارش", "اختیاری", "ltr")] : []),
  ];

  const filterBar = useFilterBar({
    fields: filterFields,
    hasActive: Object.values(filters).some(Boolean),
    onClear: () => {
      setFilters(EMPTY_FILTERS);
      setEstimate(null);
    },
  });

  const hasPrevious = page > 1;
  const hasNext = jobs ? page * pageSize < jobs.total : false;

  return (
    <div className="space-y-4">
      <PageHeader
        title={meta.title}
        description={meta.description}
        actions={
          <div className="flex flex-wrap items-end justify-end gap-3">
            {filterBar.toolbar}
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
        }
      />

      {filterBar.fields}

      <form className="card space-y-5 p-5" onSubmit={submit}>
        <div>
          <h2 className="text-base font-bold">درخواست خروجی جدید</h2>
          <p className="mt-1 text-sm text-slate-500">
            فایل در پس‌زمینه آماده می‌شود و در فهرست پایین می‌ماند.
          </p>
        </div>

        <section className="space-y-3">
          <h3 className="text-sm font-bold">محتوای باندل</h3>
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
            <div className="flex flex-wrap items-center justify-end gap-2 rounded-xl border border-slate-200 bg-slate-50/60 p-4">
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

        {estimate ? (
          <div className="grid gap-3 rounded-xl border border-brand-100 bg-brand-50/40 p-4 text-sm sm:grid-cols-3">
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

        <ErrorBox message={actionError} />
        {notice ? <p className="rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-700">{notice}</p> : null}

        <div className="flex flex-wrap items-center justify-end gap-2">
          <button className="btn" type="submit" disabled={creating}>
            {creating ? "در حال ثبت…" : "ایجاد خروجی"}
          </button>
          <button className="btn-ghost" type="button" onClick={estimateSize} disabled={estimating}>
            {estimating ? "در حال تخمین…" : "تخمین حجم"}
          </button>
        </div>
      </form>

      <section className="card overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-5 py-4">
          <h2 className="text-base font-bold">خروجی‌های من</h2>
        </div>
        <ErrorBox message={loadError} />
        <div className="overflow-x-auto">
          {!jobs ? (
            loadError ? null : <SkeletonTable columns={JOB_COLUMNS} rows={6} />
          ) : !jobs.items.length ? (
            loadError ? null : <Empty>هنوز خروجی‌ای ساخته نشده است.</Empty>
          ) : <table className="table">
            <thead>
              <tr>{JOB_COLUMNS.map(({ label }) => <th key={label}>{label}</th>)}</tr>
            </thead>
            <tbody>
              {jobs.items.map((job) => (
                <tr key={job.id}>
                  <td className="whitespace-nowrap text-sm">{fmt.dateTime(job.created_at)}</td>
                  <td>
                    <span className={`badge ${STATUS_BADGE[job.status] ?? "badge-neutral"}`}>
                      {statusLabel(job.status)}
                    </span>
                  </td>
                  <td className="min-w-32">
                    <div className="flex items-center justify-between gap-2 text-xs text-slate-500">
                      <span>{progressPercent(job)}٪</span>
                      {job.progress_total ? (
                        <span>
                          {fmt.int(job.progress_done)} از {fmt.int(job.progress_total)}
                        </span>
                      ) : null}
                    </div>
                    <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-slate-100">
                      <div
                        className="h-full rounded-full bg-[var(--color-primary)] transition-all"
                        style={{ width: `${progressPercent(job)}%` }}
                      />
                    </div>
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
                    <div className="flex flex-wrap gap-1">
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
                  </td>
                </tr>
              ))}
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
