import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { fmt, request, requestBlob } from "../api";
import { ErrorBox } from "../components/Widgets";

type LogItem = {
  ts: string;
  ts_ns: string;
  level: string;
  container: string;
  service: string;
  stream: string;
  message: string;
  raw: string;
  fields: Record<string, string>;
};

type LogPayload = {
  items: LogItem[];
  count: number;
  limit: number;
  query: string;
  via: string;
  start: string;
  end: string;
  truncated: boolean;
  meta?: { capacity?: number; retained?: number; dropped?: number } | null;
};

type LogsMeta = {
  generated_at: string;
  loki: {
    configured: boolean;
    url: string;
    available: boolean;
    containers: string[];
    services: string[];
    error: string | null;
    max_lines: number;
    max_window_hours: number;
    retention_hours: number;
  };
  aiservice: { configured: boolean; base_url: string | null; console_url: string | null };
  sources: Array<{ id: string; label: string }>;
};

type Finding = { severity: string; title: string; detail: string; action: string };

type Diagnostics = {
  generated_at: string;
  minutes: number;
  source: string;
  findings: Finding[];
  last_seen: Record<string, string | null>;
  log_errors: string | null;
  error_samples: LogItem[];
  markdown: string;
  snapshot: {
    jobs: Array<{ kind: string; status: string; count: number; oldest_seconds: number | null }>;
    calls: Array<{ status: string; count: number; oldest_seconds: number | null }>;
    meetings: Array<{ status: string; count: number; oldest_seconds: number | null }>;
    meeting_documents: Array<{ status: string; count: number; oldest_seconds: number | null }>;
    outbox: { pending: number; oldest_seconds: number | null };
  };
};

const MAX_BROWSER_LINES = 3000;
const MAX_RENDERED_LINES = 800;
const LEVELS = ["debug", "info", "warn", "error", "fatal"] as const;
const LEVEL_LABELS: Record<string, string> = {
  debug: "اشکال‌زدایی",
  info: "اطلاع",
  warn: "هشدار",
  error: "خطا",
  fatal: "بحرانی",
};
const LEVEL_TEXT: Record<string, string> = {
  debug: "text-slate-500",
  info: "text-sky-400",
  warn: "text-amber-300",
  error: "text-rose-400",
  fatal: "rounded bg-rose-600 px-1 text-white",
};
const SOURCE_LABELS: Record<string, string> = {
  platform: "کانتینرهای صداسنج (Loki)",
  aiservice: "سرویس هوش مصنوعی (ریموت)",
  aiservice_loki: "سرویس هوش مصنوعی (Loki)",
};
const MINUTE_OPTIONS = [5, 15, 60, 360, 1440];
const SEVERITY_STYLES: Record<string, string> = {
  critical: "border-rose-200 bg-rose-50 text-rose-900",
  warning: "border-amber-200 bg-amber-50 text-amber-900",
  info: "border-sky-200 bg-sky-50 text-sky-900",
};

function recordKey(item: LogItem): string {
  return `${item.ts_ns}|${item.container}|${item.message}`;
}

function levelOf(item: LogItem): string {
  return item.level || "info";
}

/** A shell-friendly local timestamp with milliseconds and Latin digits. */
function shellTime(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  const pad = (part: number, width = 2) => String(part).padStart(width, "0");
  return (
    `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ` +
    `${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}.` +
    `${pad(date.getMilliseconds(), 3)}`
  );
}

function toText(items: LogItem[]): string {
  return items
    .map((item) => {
      const fields = Object.entries(item.fields ?? {}).filter(([key]) => key !== "exception");
      const extra = fields.length ? `\n    ${fields.map(([key, value]) => `${key}=${value}`).join("  ")}` : "";
      const exception = item.fields?.exception
        ? `\n${String(item.fields.exception).split("\n").map((line) => `    ${line}`).join("\n")}`
        : "";
      return `${shellTime(item.ts)}  ${levelOf(item).toUpperCase().padEnd(5)}  ${item.container}/${item.service}  ${item.message}${extra}${exception}`;
    })
    .join("\n\n");
}

const CONTAINER_COLORS = [
  "text-emerald-300",
  "text-violet-300",
  "text-cyan-300",
  "text-orange-300",
  "text-pink-300",
  "text-lime-300",
  "text-teal-300",
];

function containerColor(name: string): string {
  let hash = 0;
  for (let index = 0; index < name.length; index += 1) {
    hash = (hash * 31 + name.charCodeAt(index)) | 0;
  }
  return CONTAINER_COLORS[Math.abs(hash) % CONTAINER_COLORS.length];
}

function copyText(text: string, label: string, onDone: (message: string) => void) {
  if (!text) {
    onDone("متنی برای کپی وجود ندارد.");
    return;
  }
  const fallback = () => {
    const area = document.createElement("textarea");
    area.value = text;
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    try {
      document.execCommand("copy");
      onDone(`${label} کپی شد.`);
    } catch {
      onDone("کپی ناموفق بود.");
    }
    document.body.removeChild(area);
  };
  if (navigator.clipboard && window.isSecureContext) {
    void navigator.clipboard.writeText(text).then(() => onDone(`${label} کپی شد.`), fallback);
  } else {
    fallback();
  }
}

export default function Logs() {
  const [meta, setMeta] = useState<LogsMeta | null>(null);
  const [metaError, setMetaError] = useState<string | null>(null);
  const [source, setSource] = useState("platform");
  const [container, setContainer] = useState("");
  const [query, setQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [minutes, setMinutes] = useState(15);
  const [limit, setLimit] = useState(500);
  const [levels, setLevels] = useState<Set<string>>(new Set(LEVELS));
  const [records, setRecords] = useState<LogItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [paused, setPaused] = useState(false);
  const [intervalMs, setIntervalMs] = useState(5000);
  const [lastPayload, setLastPayload] = useState<LogPayload | null>(null);
  const [diagnostics, setDiagnostics] = useState<Diagnostics | null>(null);
  const [diagnosing, setDiagnosing] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [refreshToken, setRefreshToken] = useState(0);
  const seen = useRef<Set<string>>(new Set());
  const termRef = useRef<HTMLDivElement | null>(null);
  const stickToBottom = useRef(true);

  useEffect(() => {
    // A different source or container is a different log stream; do not mix old lines into it.
    seen.current = new Set();
    setRecords([]);
    setLastPayload(null);
    stickToBottom.current = true;
  }, [container, source]);

  useEffect(() => {
    const timer = window.setTimeout(() => setDebouncedQuery(query.trim()), 350);
    return () => window.clearTimeout(timer);
  }, [query]);

  const loadMeta = useCallback(async () => {
    try {
      const payload = await request<LogsMeta>("/v1/admin/logs/meta");
      setMeta(payload);
      setMetaError(null);
      if (!payload.loki.available && payload.aiservice.configured) setSource("aiservice");
    } catch (err) {
      setMetaError((err as Error).message);
    }
  }, []);

  useEffect(() => {
    void loadMeta();
  }, [loadMeta]);

  const mergeItems = useCallback((incoming: LogItem[], replace: boolean) => {
    setRecords((current) => {
      const base = replace ? [] : current;
      const keys = replace ? new Set<string>() : new Set(seen.current);
      const merged = [...base];
      for (const item of incoming) {
        const key = recordKey(item);
        if (keys.has(key)) continue;
        keys.add(key);
        merged.push(item);
      }
      merged.sort((a, b) => a.ts_ns.localeCompare(b.ts_ns));
      const trimmed = merged.length > MAX_BROWSER_LINES ? merged.slice(-MAX_BROWSER_LINES) : merged;
      seen.current = new Set(trimmed.map(recordKey));
      return trimmed;
    });
  }, []);

  const levelsKey = useMemo(() => [...levels].sort().join(","), [levels]);

  useEffect(() => {
    if (paused) return;
    let cancelled = false;
    let timer: number | undefined;

    async function tick() {
      const params = new URLSearchParams({
        source,
        minutes: String(minutes),
        limit: String(limit),
      });
      if (container) params.set("container", container);
      if (debouncedQuery) params.set("q", debouncedQuery);
      for (const level of levelsKey ? levelsKey.split(",") : []) params.append("level", level);
      try {
        setLoading(true);
        const payload = await request<LogPayload>(`/v1/admin/logs/query?${params.toString()}`);
        if (cancelled) return;
        setLastPayload(payload);
        setError(null);
        mergeItems(payload.items ?? [], false);
      } catch (err) {
        if (!cancelled) setError((err as Error).message);
      } finally {
        if (!cancelled) {
          setLoading(false);
          if (intervalMs > 0) timer = window.setTimeout(() => void tick(), intervalMs);
        }
      }
    }

    void tick();
    return () => {
      cancelled = true;
      if (timer) window.clearTimeout(timer);
    };
  }, [container, debouncedQuery, intervalMs, levelsKey, limit, mergeItems, minutes, paused, refreshToken, source]);

  const refreshNow = () => {
    setPaused(false);
    setRefreshToken((value) => value + 1);
  };

  const visible = useMemo(() => {
    const allowed = new Set(levelsKey ? levelsKey.split(",") : []);
    const needle = query.trim().toLowerCase();
    return records.filter((item) => {
      if (!allowed.has(levelOf(item))) return false;
      if (!needle) return true;
      return (
        item.message.toLowerCase().includes(needle) ||
        item.service.toLowerCase().includes(needle) ||
        item.container.toLowerCase().includes(needle) ||
        (item.fields?.exception ?? "").toLowerCase().includes(needle)
      );
    });
  }, [levelsKey, query, records]);

  const rendered = visible.slice(-MAX_RENDERED_LINES);

  useEffect(() => {
    const node = termRef.current;
    if (!node || paused || !stickToBottom.current) return;
    node.scrollTop = node.scrollHeight;
  }, [paused, rendered.length]);

  const onTerminalScroll = () => {
    const node = termRef.current;
    if (!node) return;
    stickToBottom.current = node.scrollHeight - node.scrollTop - node.clientHeight < 80;
  };

  const counts = useMemo(() => {
    const output: Record<string, number> = { debug: 0, info: 0, warn: 0, error: 0, fatal: 0 };
    for (const item of records) output[levelOf(item)] = (output[levelOf(item)] ?? 0) + 1;
    return output;
  }, [records]);

  const clearBrowser = () => {
    if (!window.confirm("همه خطوط ذخیره‌شده در این مرورگر پاک شود؟ منبع لاگ روی سرور دست‌نخورده می‌ماند.")) return;
    seen.current = new Set();
    setRecords([]);
    setLastPayload(null);
    setNotice("بافر مرورگر پاک شد.");
  };

  const saveBlob = (blob: Blob, filename: string) => {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  };

  const download = () => {
    saveBlob(
      new Blob([toText(visible)], { type: "text/plain;charset=utf-8" }),
      `sedasanj-logs-${new Date().toISOString().replace(/[:.]/g, "-")}.txt`,
    );
  };

  const exportFull = async () => {
    const params = new URLSearchParams({ source, minutes: String(minutes) });
    if (container) params.set("container", container);
    if (debouncedQuery) params.set("q", debouncedQuery);
    for (const level of levelsKey ? levelsKey.split(",") : []) params.append("level", level);
    setExporting(true);
    try {
      const { blob, filename } = await requestBlob(`/v1/admin/logs/export?${params.toString()}`);
      saveBlob(
        blob,
        filename ?? `sedasanj-logs-${new Date().toISOString().replace(/[:.]/g, "-")}.txt`,
      );
      setNotice("فایل خروجی کامل ساخته شد.");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setExporting(false);
    }
  };

  const runDiagnostics = async () => {
    setDiagnosing(true);
    try {
      const payload = await request<Diagnostics>(
        `/v1/admin/logs/diagnostics?source=${encodeURIComponent(source)}&minutes=${minutes}`,
      );
      setDiagnostics(payload);
      setNotice("عکس فوری عیب‌یابی ساخته شد.");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setDiagnosing(false);
    }
  };

  const toggleLevel = (level: string) => {
    setLevels((current) => {
      const next = new Set(current);
      if (next.has(level)) next.delete(level);
      else next.add(level);
      return next;
    });
  };

  const metaIssue = meta ? (!meta.loki.configured && meta.loki.error) || meta.loki.error : null;

  return (
    <div className="space-y-4">
      <ErrorBox message={metaError ?? error} />
      {notice ? <p className="text-sm text-emerald-700" role="status">{notice}</p> : null}
      {metaIssue ? (
        <div className="rounded border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900" role="alert">
          <p className="font-bold">منبع Loki در دسترس نیست</p>
          <p className="mt-1">{metaIssue}</p>
          <p className="mt-1 text-xs">
            تنظیمات: <code dir="ltr">LOKI_URL</code> در محیط API و اجرای سرویس <code dir="ltr">loki</code>؛
            تا رفع آن، لاگ سرویس هوش مصنوعی از منبع ریموت خوانده می‌شود.
          </p>
        </div>
      ) : null}

      <div className="card space-y-3">
        <div className="flex flex-wrap items-end gap-3">
          <label className="flex flex-col gap-1 text-xs font-medium">
            منبع
            <select className="input" value={source} onChange={(event) => { setSource(event.target.value); setContainer(""); }}>
              {(meta?.sources ?? Object.entries(SOURCE_LABELS).map(([id, label]) => ({ id, label }))).map((item) => (
                <option key={item.id} value={item.id}>{item.label}</option>
              ))}
            </select>
          </label>
          <label className="flex flex-col gap-1 text-xs font-medium">
            کانتینر
            <select className="input" value={container} onChange={(event) => setContainer(event.target.value)}>
              <option value="">همه کانتینرهای این منبع</option>
              {(meta?.loki.containers ?? []).map((name) => <option key={name} value={name}>{name}</option>)}
            </select>
          </label>
          <label className="flex flex-col gap-1 text-xs font-medium">
            بازه
            <select className="input" value={minutes} onChange={(event) => setMinutes(Number(event.target.value))}>
              {MINUTE_OPTIONS.map((value) => <option key={value} value={value}>{fmt.int(value)} دقیقه</option>)}
            </select>
          </label>
          <label className="flex flex-col gap-1 text-xs font-medium">
            هر درخواست
            <select className="input" value={limit} onChange={(event) => setLimit(Number(event.target.value))}>
              {[200, 500, 1000, 2000, 5000].map((value) => <option key={value} value={value}>{fmt.int(value)} خط</option>)}
            </select>
          </label>
          <label className="flex flex-col gap-1 text-xs font-medium">
            به‌روزرسانی خودکار
            <select className="input" value={intervalMs} onChange={(event) => setIntervalMs(Number(event.target.value))}>
              <option value={0}>دستی</option>
              <option value={3000}>۳ ثانیه</option>
              <option value={5000}>۵ ثانیه</option>
              <option value={10000}>۱۰ ثانیه</option>
              <option value={30000}>۳۰ ثانیه</option>
            </select>
          </label>
          <button type="button" className="btn min-h-[42px]" onClick={() => setPaused((value) => !value)}>
            {paused ? "ادامه دنبال‌کردن" : "توقف"}
          </button>
          <button type="button" className="btn min-h-[42px]" onClick={refreshNow}>به‌روزرسانی</button>
          <button type="button" className="btn min-h-[42px]" disabled={diagnosing} onClick={() => void runDiagnostics()}>
            {diagnosing ? "در حال تحلیل…" : "تحلیل گلوگاه"}
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <input
            className="input min-w-[260px] flex-1"
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="جستجو در پیام، سرویس یا کانتینر…"
            aria-label="جستجو در لاگ"
          />
          {LEVELS.map((level) => (
            <button
              key={level}
              type="button"
              onClick={() => toggleLevel(level)}
              className={`rounded-full border px-3 py-1 text-xs font-bold ${levels.has(level) ? "border-brand-500 bg-primary-solid text-white" : "border-slate-200 bg-white text-slate-500"}`}
            >
              {LEVEL_LABELS[level]}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500">
          <span>در مرورگر: {fmt.int(records.length)} / {fmt.int(MAX_BROWSER_LINES)} خط</span>
          <span aria-hidden>·</span>
          <span>خطا: {fmt.int(counts.error + counts.fatal)}</span>
          <span aria-hidden>·</span>
          <span>هشدار: {fmt.int(counts.warn)}</span>
          {lastPayload?.meta?.retained !== undefined ? (
            <>
              <span aria-hidden>·</span>
              <span>بافر سرویس هوش مصنوعی: {fmt.int(lastPayload.meta.retained ?? 0)}</span>
            </>
          ) : null}
          {lastPayload?.query ? <span dir="ltr" className="truncate rounded bg-slate-100 px-2 py-0.5 font-mono">{lastPayload.query}</span> : null}
          {loading ? <span className="text-brand-500">در حال دریافت…</span> : null}
        </div>

        <div className="flex flex-wrap gap-2">
          <button type="button" className="btn min-h-[38px]" onClick={() => copyText(toText(records), "همه خطوط", setNotice)}>کپی همه</button>
          <button type="button" className="btn min-h-[38px]" onClick={() => copyText(toText(visible), "خطوط نمایش‌داده‌شده", setNotice)}>کپی نمایش</button>
          <button type="button" className="btn min-h-[38px]" onClick={download}>دانلود نمایش <span dir="ltr">(.txt)</span></button>
          <button type="button" className="btn min-h-[38px]" disabled={exporting} onClick={() => void exportFull()}>
            {exporting ? "در حال ساخت فایل…" : "خروجی کامل (.txt)"}
          </button>
          <button type="button" className="btn min-h-[38px]" onClick={clearBrowser}>پاک‌کردن مرورگر</button>
          {meta?.aiservice.console_url ? (
            <a className="btn min-h-[38px]" href={meta.aiservice.console_url} target="_blank" rel="noreferrer">صفحه لاگ سرویس هوش مصنوعی</a>
          ) : null}
        </div>
      </div>

      {diagnostics ? (
        <div className="card space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-bold">عکس فوری عیب‌یابی — {fmt.int(diagnostics.minutes)} دقیقه گذشته</h2>
            <div className="flex gap-2">
              <button type="button" className="btn min-h-[38px]" onClick={() => copyText(diagnostics.markdown, "گزارش", setNotice)}>کپی گزارش</button>
              <button type="button" className="btn-ghost text-xs" onClick={() => setDiagnostics(null)}>بستن</button>
            </div>
          </div>
          {diagnostics.log_errors ? <p className="rounded border border-amber-200 bg-amber-50 p-2 text-xs text-amber-900">{diagnostics.log_errors}</p> : null}
          {diagnostics.findings.length === 0 ? (
            <p className="text-sm text-emerald-700">مورد مشکوکی در این بازه پیدا نشد.</p>
          ) : (
            <div className="grid gap-2 md:grid-cols-2">
              {diagnostics.findings.map((finding, index) => (
                <div key={`${finding.title}-${index}`} className={`rounded border p-3 text-sm ${SEVERITY_STYLES[finding.severity] ?? "border-slate-200 bg-slate-50"}`}>
                  <p className="font-bold">{finding.title}</p>
                  <p className="mt-1 text-xs leading-6">{finding.detail}</p>
                  <p className="mt-2 text-xs font-medium">اقدام: {finding.action}</p>
                </div>
              ))}
            </div>
          )}
          <div className="grid gap-3 md:grid-cols-2">
            <div>
              <h3 className="mb-2 text-sm font-bold">آخرین خط هر کانتینر</h3>
              <div className="max-h-64 overflow-auto rounded border border-slate-100">
                <table className="table text-xs">
                  <thead><tr><th>کانتینر</th><th>آخرین خط</th></tr></thead>
                  <tbody>
                    {Object.entries(diagnostics.last_seen).map(([name, stamp]) => (
                      <tr key={name}><td dir="ltr" className="font-mono">{name}</td><td>{stamp ? fmt.dateTime(stamp) : "بدون لاگ در بازه"}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
            <div>
              <h3 className="mb-2 text-sm font-bold">شمارش دیتابیس</h3>
              <div className="max-h-64 overflow-auto rounded border border-slate-100">
                <table className="table text-xs">
                  <thead><tr><th>صف</th><th>وضعیت</th><th>تعداد</th><th>قدیمی‌ترین</th></tr></thead>
                  <tbody>
                    {[...diagnostics.snapshot.jobs.map((row) => ({ queue: `job:${row.kind}`, ...row })),
                      ...diagnostics.snapshot.calls.map((row) => ({ queue: "call", ...row })),
                      ...diagnostics.snapshot.meetings.map((row) => ({ queue: "meeting", ...row })),
                      ...diagnostics.snapshot.meeting_documents.map((row) => ({ queue: "document", ...row }))].map((row) => (
                      <tr key={`${row.queue}-${row.status}`}>
                        <td dir="ltr">{row.queue}</td><td dir="ltr">{row.status}</td>
                        <td>{fmt.int(row.count)}</td>
                        <td>{row.oldest_seconds ? `${fmt.int(Math.round(row.oldest_seconds / 60))} دقیقه` : "—"}</td>
                      </tr>
                    ))}
                    <tr><td dir="ltr">outbox</td><td dir="ltr">pending</td><td>{fmt.int(diagnostics.snapshot.outbox.pending)}</td><td>{diagnostics.snapshot.outbox.oldest_seconds ? `${fmt.int(Math.round(diagnostics.snapshot.outbox.oldest_seconds / 60))} دقیقه` : "—"}</td></tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      ) : null}

      <div className="overflow-hidden rounded-xl border border-slate-800 bg-[#0b1120] shadow-sm">
        <div className="flex flex-wrap items-center gap-3 border-b border-white/10 bg-[#111827] px-3 py-2 text-[11px] text-slate-400">
          <span className="flex items-center gap-1.5" aria-hidden>
            <i className="h-2.5 w-2.5 rounded-full bg-rose-400/80" />
            <i className="h-2.5 w-2.5 rounded-full bg-amber-300/80" />
            <i className="h-2.5 w-2.5 rounded-full bg-emerald-400/80" />
          </span>
          <span dir="ltr" className="truncate font-mono text-slate-300">
            tail -f {container || SOURCE_LABELS[source] || source}
          </span>
          <span className="ms-auto flex items-center gap-3">
            <span>{fmt.int(visible.length)} خط</span>
            <span className={paused ? "text-amber-300" : "text-emerald-400"}>
              {paused ? "متوقف" : loading ? "در حال دریافت…" : "زنده"}
            </span>
          </span>
        </div>
        <div
          ref={termRef}
          onScroll={onTerminalScroll}
          dir="ltr"
          className="max-h-[calc(100vh-330px)] min-h-[300px] overflow-auto py-1 font-mono text-[11.5px] leading-5"
        >
          {rendered.length === 0 ? (
            <div className="px-4 py-8 text-slate-500">
              <span className="text-emerald-400">$</span> tail -f {container || "all containers"} — خطی با این فیلترها دریافت نشد.
            </div>
          ) : (
            rendered.map((item) => {
              const key = recordKey(item);
              const level = levelOf(item);
              const fields = Object.entries(item.fields ?? {}).filter(([name]) => name !== "exception");
              const exception = item.fields?.exception;
              return (
                <div key={key} className="px-3 py-[2px] hover:bg-white/5">
                  <div className="flex items-start gap-2 whitespace-pre-wrap break-words">
                    <span className="shrink-0 text-slate-500">{shellTime(item.ts)}</span>
                    <span className={`w-12 shrink-0 font-bold ${LEVEL_TEXT[level] ?? LEVEL_TEXT.info}`}>
                      {level.toUpperCase()}
                    </span>
                    <span
                      className={`max-w-[15rem] shrink-0 truncate ${containerColor(item.container)}`}
                      title={`${item.container}/${item.service}`}
                    >
                      {item.container || "-"}
                    </span>
                    <span className="min-w-0 text-slate-200">{item.message}</span>
                  </div>
                  {fields.length ? (
                    <div className="whitespace-pre-wrap break-words pl-24 text-slate-500">
                      {fields.map(([name, value]) => `${name}=${value}`).join("  ")}
                    </div>
                  ) : null}
                  {exception ? (
                    <pre className="m-0 whitespace-pre-wrap break-words border-l-2 border-rose-900/70 pl-4 text-rose-300/80">
                      {String(exception)}
                    </pre>
                  ) : null}
                </div>
              );
            })
          )}
        </div>
      </div>
      <p className="text-xs text-slate-500">
        فقط {fmt.int(MAX_RENDERED_LINES)} خط آخر رندر می‌شود و حداکثر {fmt.int(MAX_BROWSER_LINES)} خط در حافظه مرورگر می‌ماند؛
        خطوط قدیمی‌تر خودکار حذف می‌شوند. «خروجی کامل» همان بازه و فیلترها را با تاریخ و زمان کامل از سرور
        می‌گیرد و به‌صورت فایل <span dir="ltr">.txt</span> ذخیره می‌کند. درخواست‌های خود کنسول در لاگ ثبت نمی‌شوند.
      </p>
    </div>
  );
}
