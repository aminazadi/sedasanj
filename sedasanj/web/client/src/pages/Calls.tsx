import { useToast } from "@cbi/web-shared/components/Toast";
import BulkActions, { SelectionCheckbox, useBulkSelection } from "../components/BulkActions";
import { useTablePageSize } from "../lib/useTablePagination";
import { memo, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useNavigate, useSearchParams } from "react-router-dom";
import { fmt, INTENT_LABELS, query, request, SENTIMENT_LABELS, STATUS_LABELS } from "../api";
import { isOperator, isOrgAdmin, useAuth } from "../auth";
import { Empty, ErrorBox, Pagination, SentimentBadge, StatusBadge, SummaryCell, TrajectoryBadge } from "../components/Widgets";
import JalaliDatePicker from "@cbi/web-shared/components/JalaliDatePicker";
import { FilterSelect, useFilterBar, type FilterBarField } from "@cbi/web-shared/components/FilterBar";
import type { CallDetail, CallPage, CallSummary } from "../types";
import { SkeletonTable, type SkeletonColumn } from "@cbi/web-shared/components/Skeleton";
import { useResource } from "@cbi/web-shared/lib/useResource";
import CallUploadForm from "./CallUploadForm";
import CallsExportDialog from "../components/CallsExportDialog";
import ConfirmDialog from "../components/ConfirmDialog";
import CallsPlaylist from "../components/CallsPlaylist";
import { callsView, callsFiltersKey, syncCallsFilterDraft, withCallsView } from "../lib/callsView.mjs";
import { PageHeader } from "../components/PageHeader";

interface Filters {
  from: string;
  to: string;
  q: string;
  intent: string;
  sentiment: string;
  number: string;
  status: string;
  direction: string;
}

function TrashIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true" className="h-4 w-4">
      <path d="M3 6h18" />
      <path d="M8 6V4h8v2" />
      <path d="M19 6l-1 14H6L5 6" />
      <path d="M10 11v5M14 11v5" />
    </svg>
  );
}

const EMPTY: Filters = {
  from: "",
  to: "",
  q: "",
  intent: "",
  sentiment: "",
  number: "",
  status: "",
  direction: "",
};

function filtersFromSearch(search: URLSearchParams): Filters {
  return {
    from: search.get("from") ?? "",
    to: search.get("to") ?? "",
    q: search.get("q") ?? "",
    intent: search.get("intent") ?? "",
    sentiment: search.get("sentiment") ?? "",
    number: search.get("number") ?? "",
    status: search.get("status") ?? "",
    direction: search.get("direction") ?? "",
  };
}

function pageFromSearch(search: URLSearchParams): number {
  const page = Number(search.get("page") ?? "1");
  return Number.isSafeInteger(page) && page > 0 ? page : 1;
}

function searchFromFilters(filters: Filters, page = 1, pageSize?: string | null): URLSearchParams {
  const params = new URLSearchParams();
  for (const [key, rawValue] of Object.entries(filters)) {
    const value = rawValue.trim();
    if (value) params.set(key, value);
  }
  if (page > 1) params.set("page", String(page));
  if (pageSize) params.set("page_size", pageSize);
  return params;
}

/** Phone number with the phonebook title (when there is one) above it. */
function PartyCell({ number, name }: { number: string | null; name?: string | null }) {
  return (
    <td dir="rtl" className="text-right">
      {name ? (
        <div className="text-right text-xs font-bold" dir="rtl">
          <bdi>{name}</bdi>
        </div>
      ) : null}
      <div dir="ltr" className="text-right">{number ? fmt.digits(number) : "—"}</div>
    </td>
  );
}

function callColumns(canDelete: boolean): SkeletonColumn[] {
  return [
    { label: "زمان", width: "8.5rem" },
    { label: "تماس‌گیرنده", width: "6.5rem", dir: "ltr" },
    { label: "شماره مقصد", width: "5rem", dir: "ltr" },
    { label: "مدت", width: "2.5rem" },
    { label: "خلاصه", width: "16rem", cellClassName: "max-w-sm truncate" },
    { label: "قصد", width: "4.5rem" },
    { label: "احساس", kind: "badges", dir: "rtl" },
    { label: "وضعیت", kind: "badge" },
    ...(canDelete ? [{ label: null, ariaLabel: "حذف", kind: "button" as const }] : []),
  ];
}

const FIRST_LOAD_ROWS = 10;
const EMPTY_PREVIOUS_ROWS = 5;

/** Owns the calls data: only this subtree reloads when filters or the page change. */
const CallsTableSection = memo(function CallsTableSection({
  applied,
  pageIndex,
  reloadKey,
  refreshTarget,
  canDelete,
  onPage,
  view,
  callId,
  onSelectCall,
}: {
  applied: Filters;
  pageIndex: number;
  reloadKey: number;
  refreshTarget: HTMLDivElement | null;
  canDelete: boolean;
  onPage: (page: number) => void;
  view: "playlist" | "table";
  callId: string | null;
  onSelectCall: (id: string | null) => void;
}) {
  const notify = useToast();
  const [PAGE_SIZE] = useTablePageSize();
  const navigate = useNavigate();
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [deleteCandidate, setDeleteCandidate] = useState<CallSummary | null>(null);
  const [playlistRevision, setPlaylistRevision] = useState(0);
  const [actionError, setActionError] = useState<string | null>(null);
  const appliedKey = JSON.stringify(applied);
  const [bulkBusy, setBulkBusy] = useState(false);
  const { selected, setSelected, toggle } = useBulkSelection(`${appliedKey}:${pageIndex}:${PAGE_SIZE}`);

  const playlist = view === "playlist";
  const listScope = playlist ? `playlist:${appliedKey}` : `${appliedKey}:${pageIndex}:${PAGE_SIZE}`;
  const loadPlaylistPage = useCallback((cursor: string | null, signal: AbortSignal) =>
    request<CallPage>(`/v1/calls${query({ ...applied, cursor, limit: 25 })}`, { signal }), [applied]);
  const calls = useResource<CallPage & { scope: string }>(async (signal) => {
    if (playlist) return { ...await loadPlaylistPage(null, signal), scope: listScope };
    const response = await request<CallPage>(`/v1/calls${query({ ...applied, offset: pageIndex * PAGE_SIZE, limit: PAGE_SIZE })}`, { signal });
    if (response.total > 0 && pageIndex >= response.pages) {
      // Past the last page: move to it; this request is superseded by the one the new URL triggers.
      onPage(response.pages);
      return new Promise<never>(() => {});
    }
    return { ...response, scope: listScope };
  }, [listScope, reloadKey]);

  const items = calls.data?.items ?? [];
  const pages = calls.data?.pages ?? 1;
  const columns = callColumns(canDelete);

  useEffect(() => {
    const active = items.filter((call) => call.processing);
    if (bulkBusy || active.length === 0) return;
    const controller = new AbortController();
    let timer: number;

    async function poll() {
      if (document.visibilityState === "visible") {
        try {
          for (let offset = 0; offset < active.length; offset += 100) {
            const chunk = active.slice(offset, offset + 100);
            const params = new URLSearchParams(chunk.map((call) => ["ids", call.id]));
            const versions = await request<Record<string, string>>(
              `/v1/calls/processing-versions?${params}`,
              { signal: controller.signal },
            );
            if (controller.signal.aborted) return;
            if (chunk.some((call) => Date.parse(versions[call.id] ?? "") !== Date.parse(call.updated_at))) {
              calls.reload({ silent: true });
              break;
            }
          }
        } catch {
          // Keep the current list while a poll is unavailable.
        }
      }
      if (!controller.signal.aborted) timer = window.setTimeout(() => void poll(), 5000);
    }

    timer = window.setTimeout(() => void poll(), 5000);
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [bulkBusy, items, calls.reload]);

  async function deleteCall(call: CallSummary) {
    setDeletingId(call.id);
    setActionError(null);
    try {
      await request<void>(`/v1/calls/${call.id}`, { method: "DELETE" });
      notify("تماس حذف شد.");
      setDeleteCandidate(null);
      if (playlist) {
        if (callId === call.id) onSelectCall(null);
        setPlaylistRevision((revision) => revision + 1);
        calls.reload();
      } else if (items.length === 1 && pageIndex > 0) onPage(pageIndex);
      else calls.reload();
    } catch (err) {
      setActionError((err as Error).message);
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <>
      {refreshTarget ? createPortal(
        <button
          type="button"
          className="btn inline-flex h-[42px] w-[42px] items-center justify-center p-0"
          onClick={() => calls.reload()}
          disabled={bulkBusy || calls.loading}
          aria-busy={calls.loading}
          aria-label={calls.loading ? "در حال بروزرسانی تماس‌ها" : "بروزرسانی تماس‌ها"}
          title="بروزرسانی تماس‌ها"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className="h-4 w-4">
            <path d="M20 7v5h-5M4 17v-5h5" />
            <path d="M6.1 7a7 7 0 0 1 11.6-2L20 8M4 16l2.3 3A7 7 0 0 0 17.9 17" />
          </svg>
        </button>,
        refreshTarget,
      ) : null}
      <ErrorBox message={calls.error} />
      <ErrorBox message={actionError} transient />

      <div className={view === "table" ? "card" : "calls-playlist overflow-clip border border-[color:var(--line)] bg-canvas"}>
        {view === "table" ? <BulkActions disabled={calls.loading} selected={selected} setSelected={setSelected} onBusy={setBulkBusy} onComplete={() => calls.reload()} actions={[
          { label: "تحلیل مجدد", eligible: (id) => items.some((call) => call.id === id && !call.processing && ["answered", "voicemail"].includes(call.call_type)), execute: (id) => request(`/v1/calls/${id}/reanalyze`, { method: "POST" }) },
          { label: "پردازش مجدد صوت", eligible: (id) => items.some((call) => call.id === id && !call.processing && ["answered", "voicemail"].includes(call.call_type)), execute: async (id) => {
            const detail = await request<CallDetail>(`/v1/calls/${id}`);
            if (!detail.can_retry_transcription) throw new Error("پردازش مجدد صوت برای این مورد مجاز نیست؛ وضعیت را در جزئیات بررسی کنید.");
            return request(`/v1/calls/${id}/retry-transcription`, { method: "POST" });
          } },
          ...(canDelete ? [{ label: "حذف", destructive: true, eligible: (id: string) => items.some((call) => call.id === id), execute: (id: string) => request(`/v1/calls/${id}`, { method: "DELETE" }) }] : []),
        ]} /> : null}
        {view === "playlist" ? (
          <CallsPlaylist
            key={`${listScope}:${reloadKey}:${playlistRevision}:${calls.data?.next_cursor ?? ""}`}
            cursor={calls.data?.scope === listScope ? calls.data.next_cursor : null}
            loadPage={loadPlaylistPage}
            initialItems={calls.data?.scope === listScope ? items : []}
            loading={calls.loading || (!calls.error && calls.data?.scope !== listScope)}
            selectedId={callId}
            onSelect={onSelectCall}
            onDelete={canDelete ? setDeleteCandidate : undefined}
            voicemailOnly={applied.status === "voicemail"}
          />
        ) : calls.loading ? (
          <SkeletonTable columns={columns} rows={calls.data ? Math.min(items.length || EMPTY_PREVIOUS_ROWS, PAGE_SIZE) : FIRST_LOAD_ROWS} />
        ) : items.length === 0 ? (
          <Empty />
        ) : (
          <table className="table" dir="rtl">
            <thead>
              <tr>
                <th><SelectionCheckbox label="انتخاب همه موارد این صفحه" checked={items.length > 0 && items.every((item) => selected.includes(item.id))} mixed={items.some((item) => selected.includes(item.id)) && !items.every((item) => selected.includes(item.id))} disabled={bulkBusy} onChange={() => setSelected(items.every((item) => selected.includes(item.id)) ? [] : items.map((item) => item.id))} /></th>
                {columns.map((column, index) => (
                  <th key={index} aria-label={column.ariaLabel}>{column.label}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {items.map((call) => (
                <tr
                  key={call.id}
                  className="table-row-link"
                  role="link"
                  tabIndex={0}
                  onClick={() => navigate(`/calls/${call.id}`)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" || event.key === " ") {
                      event.preventDefault();
                      navigate(`/calls/${call.id}`);
                    }
                  }}
                >
                  <td onClick={(event) => event.stopPropagation()} onKeyDown={(event) => event.stopPropagation()}><SelectionCheckbox label={`انتخاب مورد ${call.id}`} checked={selected.includes(call.id)} disabled={bulkBusy} onChange={() => toggle(call.id)} /></td>
                  <td>{fmt.dateTime(call.started_at)}</td>
                  <PartyCell number={call.caller_number} name={call.caller_name} />
                  <PartyCell number={call.dialed_number} name={call.dialed_name} />
                  <td>{fmt.duration(call.duration_ms)}</td>
                  <SummaryCell summary={call.summary} />
                  <td>{call.intent ? (INTENT_LABELS[call.intent] ?? call.intent) : "—"}</td>
                  <td dir="rtl">
                    <span className="inline-flex flex-wrap items-center gap-1" dir="rtl">
                      <SentimentBadge sentiment={call.sentiment} />
                      <TrajectoryBadge trajectory={call.sentiment_trajectory} />
                    </span>
                  </td>
                  <td>
                    <StatusBadge status={call.call_type === "answered" ? call.status : call.call_type} />
                  </td>
                  {canDelete ? (
                    <td>
                      <button
                        type="button"
                        className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-rose-600 transition hover:bg-rose-50 disabled:cursor-not-allowed disabled:opacity-50"
                        aria-label="حذف تماس"
                        title="حذف تماس"
                        disabled={bulkBusy || deletingId === call.id}
                        onClick={(event) => {
                          event.stopPropagation();
                          setDeleteCandidate(call);
                        }}
                        onKeyDown={(event) => event.stopPropagation()}
                      >
                        <TrashIcon />
                      </button>
                    </td>
                  ) : null}
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {!playlist && <Pagination
          page={pageIndex + 1}
          hasPrevious={pageIndex > 0}
          hasNext={pageIndex + 1 < pages}
          total={calls.data?.total}
          loading={bulkBusy || calls.loading}
          onPrevious={() => onPage(pageIndex)}
          onNext={() => onPage(pageIndex + 2)}
        />}
      </div>
      <ConfirmDialog
        open={Boolean(deleteCandidate)}
        title="حذف تماس"
        description="این تماس، فایل صوتی، متن، تحلیل‌ها و کارهای مرتبط برای همیشه حذف می‌شوند. این عملیات قابل بازگشت نیست."
        confirmLabel="حذف تماس"
        destructive
        busy={Boolean(deletingId)}
        onCancel={() => setDeleteCandidate(null)}
        onConfirm={() => { if (deleteCandidate) void deleteCall(deleteCandidate); }}
      />
    </>
  );
});

/** Calls list; `voicemailOnly` pins it to voicemail messages (call_type = voicemail) and hides the status filter. */
export default function Calls({ voicemailOnly = false }: { voicemailOnly?: boolean }) {
  const [searchParams, setSearchParams] = useSearchParams();
  const { session } = useAuth();
  const operator = isOperator(session?.role);
  const canDelete = isOrgAdmin(session?.role);
  const searchKey = callsFiltersKey(searchParams);
  const view = callsView(searchParams);
  const callId = searchParams.get("call");
  const pageSizeParam = searchParams.get("page_size");
  const applied = useMemo(() => {
    const fromUrl = filtersFromSearch(new URLSearchParams(searchKey));
    return voicemailOnly ? { ...fromUrl, status: "" } : fromUrl;
  }, [searchKey, voicemailOnly]);
  // What is sent to the API: the pinned voicemail type is never written to the URL.
  const effective = useMemo(() => (voicemailOnly ? { ...applied, status: "voicemail" } : applied), [applied, voicemailOnly]);
  const pageIndex = pageFromSearch(searchParams) - 1;
  const [filters, setFilters] = useState<Filters>(applied);
  const previousApplied = useRef(applied);
  const [reloadKey, setReloadKey] = useState(0);
  const [refreshTarget, setRefreshTarget] = useState<HTMLDivElement | null>(null);
  const [exportOpen, setExportOpen] = useState(false);
  const [search, setSearch] = useState(applied.q);
  const hasAppliedFilters = Object.values(applied).some(Boolean);

  useEffect(() => {
    setFilters((draft) => syncCallsFilterDraft(draft, previousApplied.current, applied));
    previousApplied.current = applied;
    setSearch(applied.q);
  }, [applied]);

  // The search box applies itself shortly after typing stops, keeping the other applied filters.
  useEffect(() => {
    const next = search.trim();
    if (next === applied.q) return;
    const timer = window.setTimeout(() => setSearchParams(withCallsView(searchFromFilters({ ...applied, q: next }, 1, pageSizeParam), view)), 200);
    return () => window.clearTimeout(timer);
  }, [search, applied, pageSizeParam, setSearchParams, view]);

  function updateSearch(next: Filters, page = 1) {
    setSearchParams(withCallsView(searchFromFilters(next, page, pageSizeParam), view));
  }

  // Stable between keystrokes in the filter fields, so the table section is not re-rendered by them.
  const goToPage = useCallback((page: number) => {
    setSearchParams(withCallsView(searchFromFilters(applied, page, pageSizeParam), view));
  }, [applied, pageSizeParam, setSearchParams, view]);

  const selectCall = useCallback((id: string | null) => {
    setSearchParams((current) => {
      const next = new URLSearchParams(current);
      if (id) next.set("call", id);
      else next.delete("call");
      return next;
    }, { preventScrollReset: true });
  }, [setSearchParams]);

  function resetField(key: keyof Filters) {
    setFilters((current) => ({ ...current, [key]: "" }));
    if (applied[key]) updateSearch({ ...applied, [key]: "" });
  }

  const allFilterFields: FilterBarField[] = [
    {
      id: "from",
      label: "از تاریخ",
      active: Boolean(filters.from),
      onRemove: () => resetField("from"),
      control: <JalaliDatePicker value={filters.from} onChange={(from) => setFilters({ ...filters, from })} placeholder="انتخاب تاریخ" />,
    },
    {
      id: "to",
      label: "تا تاریخ",
      active: Boolean(filters.to),
      onRemove: () => resetField("to"),
      control: <JalaliDatePicker value={filters.to} onChange={(to) => setFilters({ ...filters, to })} placeholder="انتخاب تاریخ" />,
    },
    {
      id: "number",
      label: "شماره",
      active: Boolean(filters.number),
      onRemove: () => resetField("number"),
      control: <input className="input" dir="ltr" value={fmt.digits(filters.number)} onChange={(event) => setFilters({ ...filters, number: fmt.latinDigits(event.target.value) })} />,
    },
    {
      id: "intent",
      label: "قصد",
      active: Boolean(filters.intent),
      onRemove: () => resetField("intent"),
      control: <FilterSelect value={filters.intent} onChange={(intent) => setFilters({ ...filters, intent })} options={Object.entries(INTENT_LABELS).map(([value, label]) => ({ value, label }))} />,
    },
    {
      id: "sentiment",
      label: "احساس",
      active: Boolean(filters.sentiment),
      onRemove: () => resetField("sentiment"),
      control: <FilterSelect value={filters.sentiment} onChange={(sentiment) => setFilters({ ...filters, sentiment })} options={Object.entries(SENTIMENT_LABELS).map(([value, label]) => ({ value, label }))} />,
    },
    {
      id: "status",
      label: "وضعیت",
      active: Boolean(filters.status),
      onRemove: () => resetField("status"),
      control: (
        <FilterSelect
          value={filters.status}
          onChange={(status) => setFilters({ ...filters, status })}
          options={[
            { value: "answered", label: "پاسخ‌داده‌شده" },
            ...Object.entries(STATUS_LABELS).filter(([key]) => key !== "missed" && key !== "answered").map(([value, label]) => ({ value, label })),
          ]}
        />
      ),
    },
    {
      id: "direction",
      label: "جهت تماس",
      active: Boolean(filters.direction),
      onRemove: () => resetField("direction"),
      control: <FilterSelect value={filters.direction} onChange={(direction) => setFilters({ ...filters, direction })} options={[{ value: "inbound", label: "ورودی" }, { value: "outbound", label: "خروجی" }, { value: "internal", label: "داخلی" }]} />,
    },
  ];

  const callFilterFields = voicemailOnly ? allFilterFields.filter((field) => field.id !== "status") : allFilterFields;

  const filterBar = useFilterBar({
    hasActive: hasAppliedFilters || Object.values(filters).some(Boolean),
    onClear: () => {
      setFilters(EMPTY);
      setSearch("");
      updateSearch(EMPTY);
    },
    onApply: () => updateSearch({ ...filters, q: search.trim() }),
    fields: callFilterFields,
  });

  return (
    <div className="space-y-4">
      <PageHeader
        title={voicemailOnly ? "پیام‌های صوتی" : "تماس‌ها"}
        description={voicemailOnly ? (operator ? "فقط پیام‌های صوتی که شماره موبایل یا داخلی شما یک سمت آن باشد." : "فهرست و جست‌وجوی پیام‌های صوتی گذاشته‌شده در پیام‌گیر") : operator ? "فقط تماس‌هایی که شماره موبایل یا داخلی شما یک سمت آن باشد." : "فهرست و جست‌وجوی مکالمات سازمان"}
        actions={<div className="flex flex-wrap items-end justify-end gap-3">{voicemailOnly ? null : <CallUploadForm onUploaded={() => setReloadKey((key) => key + 1)} />}{filterBar.toolbar}</div>}
      />
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative min-w-[min(100%,16rem)] flex-1">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true" className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400">
            <circle cx="11" cy="11" r="7" />
            <path d="M20 20l-3.5-3.5" />
          </svg>
          <input
            className="input w-full pr-10"
            type="search"
            value={search}
            maxLength={200}
            placeholder={voicemailOnly ? "جست‌وجو در متن پیام، خلاصه، شماره و نام مخاطب" : "جست‌وجو در متن مکالمه، خلاصه، شماره و نام مخاطب"}
            aria-label={voicemailOnly ? "جست‌وجو در پیام‌های صوتی" : "جست‌وجو در تماس‌ها"}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>
        <div className="segmented-control inline-flex min-h-[42px] shrink-0 border border-[color:var(--line)] bg-canvas" role="group" aria-label="حالت نمایش">
          {(["playlist", "table"] as const).map((mode) => (
            <button
              key={mode}
              type="button"
              aria-pressed={view === mode}
              onClick={() => setSearchParams((current) => withCallsView(current, mode), { preventScrollReset: true })}
              className={`inline-flex items-center justify-center gap-2 px-3 text-sm focus-visible:z-10 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--color-primary)] ${view === mode ? "bg-[var(--color-primary)] text-white" : "text-ink hover:bg-[var(--color-selected)]"}`}
            >
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className="h-4 w-4 shrink-0">
                {mode === "playlist" ? <><path d="M4 6h12M4 10h12M4 14h7" /><path d="m15 14 5 3-5 3z" /></> : <><rect x="3" y="4" width="18" height="16" /><path d="M3 10h18M3 15h18M10 4v16" /></>}
              </svg>
              {mode === "playlist" ? "پلی‌لیست" : "جدول"}
            </button>
          ))}
        </div>
        <div ref={setRefreshTarget} className="flex shrink-0 items-center" />
        <button type="button" className="btn inline-flex min-h-[42px] items-center gap-2 px-5" onClick={() => setExportOpen(true)}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className="h-4 w-4">
            <path d="M12 4v11M7 11l5 5 5-5M5 20h14" />
          </svg>
          خروجی
        </button>
      </div>
      {filterBar.fields}
      <CallsExportDialog open={exportOpen} filters={effective} operator={operator} onClose={() => setExportOpen(false)} />
      <CallsTableSection refreshTarget={refreshTarget} applied={effective} pageIndex={pageIndex} reloadKey={reloadKey} canDelete={canDelete} onPage={goToPage} view={view} callId={callId} onSelectCall={selectCall} />
    </div>
  );
}
