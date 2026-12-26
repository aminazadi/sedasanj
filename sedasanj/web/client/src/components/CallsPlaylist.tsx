import { phoneKey } from "../lib/contactImport.mjs";
import { useCallContact } from "./useCallContact";
import { Fragment, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Skeleton } from "@cbi/web-shared/components/Skeleton";
import { useResource } from "@cbi/web-shared/lib/useResource";
import { ApiError, fmt, request, STATUS_LABELS } from "../api";
import VoiceCallButton from "./voice/VoiceCallButton";
import { CAN_HEAR_AUDIO, useAuth } from "../auth";
import { canQueueCall, nextPlaylistRecording, selectedPlaylistIndex } from "../lib/callsView.mjs";
import type { CallDetail, CallPage, CallSummary } from "../types";
import AudioWaveformPlayer, { CompactAudioPlayerSkeleton } from "./AudioWaveformPlayer";
import CallsPlaylistDetails, { playlistButtonClass, playlistHeaderClass } from "./CallsPlaylistDetails";
import { CallStateArt } from "./CallStateArt";
import ProcessingIndicator from "./ProcessingIndicator";
import { SentimentBadge, statusTone } from "./Widgets";

const rowClass = "flex min-h-[72px] items-center border-s-[3px] px-1";
const rowContentClass = "min-w-0 flex-1 px-1 py-2";
const rowButtonClass = "grid h-9 w-8 shrink-0 place-items-center focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--color-primary)] disabled:opacity-40";
const dayFormat = new Intl.DateTimeFormat("fa-IR-u-ca-persian", { dateStyle: "long", timeZone: "Asia/Tehran" });
const directionLabels: Record<string, string> = { inbound: "ورودی", outbound: "خروجی", internal: "داخلی", external: "خارجی" };
const audioErrorCode = "call_playlist_playback_failed";
const autoNextStorageKey = "sedasanj.callsPlaylist.autoNext";

function readAutoNext() {
  try {
    return window.localStorage.getItem(autoNextStorageKey) === "1";
  } catch {
    return false;
  }
}

function PlayIcon({ playing = false }: { playing?: boolean }) {
  if (playing) return <span className="playlist-equalizer" aria-hidden="true"><span /><span /><span /></span>;
  return (
    <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" fill="currentColor" aria-hidden="true">
      <path d="M7 4v16l13-8z" />
    </svg>
  );
}

function PlaylistRowsSkeleton({ count, canHear }: { count: number; canHear: boolean }) {
  return Array.from({ length: count }, (_, index) => (
    <li key={index} aria-hidden="true" className={`${rowClass} border-transparent bg-canvas`}>
      <div className={rowContentClass}>
        <div className="flex h-6 items-center gap-1.5">
          <Skeleton className={`h-3.5 ${index % 2 ? "w-20" : "w-28"}`} />
          <Skeleton className="h-2 w-3" />
          <Skeleton className="h-3.5 w-10" />
        </div>
        <div className="mt-1 flex h-5 items-center gap-2">
          <Skeleton className="h-3 w-12" />
          <Skeleton className="h-3 w-7" />
          <Skeleton className="h-3 w-24" />
        </div>
      </div>
      {canHear && <Skeleton className="h-8 w-8 shrink-0" />}
      <Skeleton className="h-8 w-8 shrink-0" />
    </li>
  ));
}

function PlaylistAudio({
  call, available, requested, onRequestHandled, onPlayingChange, onEnded,
}: {
  call: CallSummary;
  available: boolean | undefined;
  requested: boolean;
  onRequestHandled: () => void;
  onPlayingChange: (playing: boolean) => void;
  onEnded: () => void;
}) {
  const audioRef = useRef<HTMLAudioElement>(null);
  const [attempt, setAttempt] = useState(1);
  const [src, setSrc] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  const [removed, setRemoved] = useState(false);
  const [retryRequested, setRetryRequested] = useState(false);
  const onRequestHandledRef = useRef(onRequestHandled);
  onRequestHandledRef.current = onRequestHandled;
  const loading = !src && !failed && !removed;

  useEffect(() => {
    if ((!requested && !retryRequested) || available === undefined) return;
    if (!available || removed) {
      onRequestHandledRef.current();
      setRetryRequested(false);
      return;
    }
    if (loading) return;
    if (src && audioRef.current) {
      const audio = audioRef.current;
      onRequestHandledRef.current();
      setRetryRequested(false);
      if (audio.paused) void audio.play().catch(() => {
        if (audioRef.current === audio) setFailed(true);
      });
      else audio.pause();
    } else if (failed) {
      setFailed(false);
      setAttempt((value) => value + 1);
    }
  }, [requested, retryRequested, available, loading, removed, src, failed]);

  useEffect(() => {
    if (!attempt || available !== true) return;
    const controller = new AbortController();
    const path = `/v1/calls/${call.id}/audio`;
    void request(`${path}/session`, { method: "POST", signal: controller.signal })
      .then(() => {
        if (!controller.signal.aborted) setSrc(`${path}/content`);
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        onRequestHandledRef.current();
        setRetryRequested(false);
        if (error instanceof ApiError && error.status === 404) setRemoved(true);
        else setFailed(true);
      });
    return () => controller.abort();
  }, [attempt, available, call.id]);

  if (available === false || removed) {
    return (
      <p className="flex min-h-9 items-center text-xs text-[var(--color-neutral)]" role="status">
        {canQueueCall(call) ? "فایل صوتی از سرور صداسنج حذف شده است." : "برای این تماس فایل صوتی ثبت نشده است."}
      </p>
    );
  }
  if (available === undefined || loading) return <CompactAudioPlayerSkeleton preparing />;

  return (
    <div className="space-y-2">
      {src && (
        <AudioWaveformPlayer
          audioRef={audioRef}
          src={src}
          downloadName={`call-${call.id}-audio`}
          title={call.call_type === "voicemail" ? "فایل پیام صوتی" : "فایل صوتی تماس"}
          streaming
          compact
          autoPlay={false}
          onPlayingChange={(playing) => {
            if (playing) setFailed(false);
            onPlayingChange(playing);
          }}
          onAutoplayBlocked={() => setFailed(true)}
          onEnded={onEnded}
          onError={() => { setSrc(null); setFailed(true); onPlayingChange(false); }}
        />
      )}
      {!src && (
        <button
          type="button"
          className="flex h-9 w-9 items-center justify-center bg-[var(--color-primary)] text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)]"
          aria-label="تلاش دوباره برای پخش"
          onClick={() => setRetryRequested(true)}
        >
          <PlayIcon />
        </button>
      )}
      {failed && (
        <p role="alert" className="text-sm text-rose-700 dark:text-rose-300">
          پخش صوت ممکن نبود. اتصال را بررسی کنید و دوباره دکمه پخش را بزنید.
          <code dir="ltr" className="mt-1 block text-[10px]">{audioErrorCode}</code>
        </p>
      )}
    </div>
  );
}

export default function CallsPlaylist({
  initialItems, cursor, loadPage, loading, selectedId, onSelect, onDelete, voicemailOnly = false,
}: {
  initialItems: CallSummary[];
  cursor: string | null;
  loadPage: (cursor: string, signal: AbortSignal) => Promise<CallPage>;
  loading: boolean;
  selectedId: string | null;
  onSelect: (id: string) => void;
  onDelete?: (call: CallSummary) => void;
  voicemailOnly?: boolean;
}) {
  const { session } = useAuth();
  const canHear = Boolean(session && CAN_HEAR_AUDIO.includes(session.role));
  const [extra, setExtra] = useState<{ items: CallSummary[]; cursor: string | null }>();
  const [loadingMore, setLoadingMore] = useState(false);
  const [loadError, setLoadError] = useState(false);
  const pending = useRef<AbortController | null>(null);
  const list = useRef<HTMLUListElement>(null);
  const sentinel = useRef<HTMLLIElement>(null);
  const [names, setNames] = useState(new Map<string, string>());
  const contact = useCallContact(saved => {
    setNames(previous => new Map(previous).set(saved.phone_number, saved.name));
  });
  const nextCursor = extra ? extra.cursor : cursor;
  const items = useMemo(() => {
    const calls = new Map(initialItems.map((item) => [item.id, item]));
    for (const item of extra?.items ?? []) {
      if (!calls.has(item.id)) calls.set(item.id, item);
    }
    return Array.from(calls.values(), item => names.size ? {
      ...item,
      caller_name: item.caller_name || names.get(phoneKey(item.caller_number ?? "") ?? ""),
      dialed_name: item.dialed_name || names.get(phoneKey(item.dialed_number ?? "") ?? ""),
    } : item);
  }, [initialItems, extra, names]);

  const loadMore = useCallback(async () => {
    if (!nextCursor || pending.current || loading) return;
    const controller = new AbortController();
    pending.current = controller;
    setLoadingMore(true);
    setLoadError(false);
    try {
      const page = await loadPage(nextCursor, controller.signal);
      if (controller.signal.aborted) return;
      setExtra((current) => ({
        items: [...(current?.items ?? []), ...page.items],
        cursor: page.next_cursor === nextCursor ? null : page.next_cursor,
      }));
    } catch {
      if (!controller.signal.aborted) setLoadError(true);
    } finally {
      if (!controller.signal.aborted) {
        pending.current = null;
        setLoadingMore(false);
      }
    }
  }, [loadPage, loading, nextCursor]);

  useEffect(() => () => {
    pending.current?.abort();
    pending.current = null;
  }, []);

  useEffect(() => {
    if (!nextCursor || loadingMore || loadError || !sentinel.current) return;
    if (selectedId && !items.some((item) => item.id === selectedId)) {
      void loadMore();
      return;
    }
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) void loadMore();
    }, { root: list.current, rootMargin: "0px 0px 120px 0px" });
    observer.observe(sentinel.current);
    return () => observer.disconnect();
  }, [items, loadError, loadMore, loadingMore, nextCursor, selectedId]);

  const index = selectedPlaylistIndex(items, selectedId);
  const call = items[index];
  const [requestedId, setRequestedId] = useState<string | null>(null);
  const [playingId, setPlayingId] = useState<string | null>(null);
  const [autoNext, setAutoNext] = useState(readAutoNext);
  const [desktop, setDesktop] = useState(() => window.matchMedia("(min-width: 1280px)").matches);
  const [dialogOpen, setDialogOpen] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    try {
      window.localStorage.setItem(autoNextStorageKey, autoNext ? "1" : "0");
    } catch {
      // Playback still works when storage is disabled.
    }
  }, [autoNext]);

  useEffect(() => {
    const media = window.matchMedia("(min-width: 1280px)");
    function updateLayout() {
      setDesktop(media.matches);
      if (media.matches) setDialogOpen(false);
    }
    media.addEventListener("change", updateLayout);
    updateLayout();
    return () => media.removeEventListener("change", updateLayout);
  }, []);

  const showDialog = !desktop && dialogOpen && Boolean(call);
  useEffect(() => {
    const element = dialog.current;
    if (showDialog && element && !element.open) element.showModal();
  }, [showDialog]);

  const layout = useRef<HTMLDivElement>(null);
  const listPlayer = useRef<HTMLDivElement>(null);
  const dialogPlayer = useRef<HTMLDivElement>(null);
  const [playerHost] = useState(() => document.createElement("div"));
  const [height, setHeight] = useState<number>();

  useLayoutEffect(() => {
    (showDialog ? dialogPlayer.current : listPlayer.current)?.appendChild(playerHost);
  }, [canHear, call?.id, playerHost, showDialog]);

  useLayoutEffect(() => {
    const frame = layout.current;
    const main = frame?.closest("main");
    if (!frame || !main) return;
    function measure() {
      if (!frame || !main || !frame.parentElement) return;
      const documentTop = frame.getBoundingClientRect().top + window.scrollY;
      const bottomPadding = parseFloat(getComputedStyle(main).paddingBottom);
      const bottomBorder = parseFloat(getComputedStyle(frame.parentElement).borderBottomWidth);
      setHeight(Math.max(240, Math.floor(window.innerHeight - documentTop - bottomPadding - bottomBorder)));
    }
    const observer = new ResizeObserver(measure);
    observer.observe(main);
    main.querySelectorAll(":scope > *, :scope > * > *").forEach((element) => {
      if (!element.contains(frame)) observer.observe(element);
    });
    window.addEventListener("resize", measure);
    measure();
    return () => {
      observer.disconnect();
      window.removeEventListener("resize", measure);
    };
  }, []);

  const detailId = desktop || showDialog ? call?.id : undefined;
  const detail = useResource<CallDetail | undefined>(
    (signal) => detailId ? request<CallDetail>(`/v1/calls/${detailId}`, { signal }) : Promise.resolve(undefined),
    [detailId, detailId ? call?.updated_at : undefined],
  );
  const currentDetail = detail.data?.id === call?.id ? detail.data : undefined;
  const detailError = detailId !== undefined && detail.status === "error";
  const detailLoading = Boolean(detailId && !currentDetail && !detailError);
  const details = call ? <CallsPlaylistDetails
    key={call.id}
    call={call}
    detail={currentDetail}
    loading={detailLoading}
    onRetry={detailError ? detail.reload : undefined}
  /> : null;

  function choose(item: CallSummary, play = false) {
    setRequestedId(play ? item.id : null);
    if (item.id !== call?.id) setPlayingId(null);
    if (item.id !== selectedId) onSelect(item.id);
  }

  return (
    <div ref={layout} style={{ height }} className="relative grid min-w-0 xl:grid-cols-[clamp(19rem,25%,23rem)_minmax(0,1fr)] xl:grid-rows-[minmax(0,1fr)]" dir="rtl">
      <aside className="assistant-sidebar flex min-h-0 min-w-0 flex-col border-b border-[color:var(--line)] xl:border-b-0 xl:border-e" aria-label="فهرست پخش">
        <header className={playlistHeaderClass}>
          <h2 className="text-base font-medium text-ink">فهرست پخش</h2>
          {canHear && <span className="group relative inline-flex">
          <button
            type="button"
            role="switch"
            aria-checked={autoNext}
            aria-label="پخش خودکار بعدی"
            aria-describedby="playlist-auto-next-tooltip"
            disabled={!call || loading}
            onClick={() => setAutoNext((enabled) => !enabled)}
            className={`switch-track relative h-6 w-11 shrink-0 border-0 p-0 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)] disabled:opacity-50 ${autoNext ? "bg-[var(--color-primary)]" : "bg-[var(--color-neutral)]"}`}
            dir="ltr"
          >
            <span className={`switch-thumb absolute start-[2px] top-[2px] flex h-5 w-5 items-center justify-center bg-white text-[var(--color-primary)] shadow-sm transition-transform duration-300 ease-[cubic-bezier(0.34,1.56,0.64,1)] ${autoNext ? "translate-x-5" : "translate-x-0"}`} aria-hidden="true">
              <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="currentColor"><path d="M5 5v14l9-7-9-7Zm11 0h3v14h-3z" />{!autoNext && <path d="M3 3 21 21" stroke="currentColor" strokeWidth="2" />}</svg>
            </span>
          </button>
          <span id="playlist-auto-next-tooltip" role="tooltip" className="pointer-events-none absolute end-0 top-full z-30 mt-2 w-max max-w-48 border border-[color:var(--line)] bg-canvas px-2 py-1 text-xs leading-5 text-ink opacity-0 shadow-sm transition-opacity group-hover:opacity-100 group-focus-within:opacity-100">پخش خودکار بعدی</span>
          </span>}
        </header>
        {contact.dialog}
        {loading && <span className="sr-only" role="status">در حال دریافت فهرست پخش…</span>}
        <ul ref={list} aria-busy={loading} className={`relative min-h-0 flex-1 divide-y divide-[color:var(--line)] overflow-y-auto overscroll-contain ${!items.length && !loading ? "flex flex-col" : ""}`}>
          {!items.length && (loading ? <PlaylistRowsSkeleton count={6} canHear={canHear} /> : (
            <li className="grid min-h-48 flex-1 place-content-center justify-items-center gap-3 p-6 text-center text-sm text-[var(--color-neutral)]">
              <CallStateArt section="playlist" compact />
              <p>موردی در فهرست پخش نیست.</p>
            </li>
          ))}
          {items.map((item, position) => {
            const day = dayFormat.format(new Date(item.started_at));
            const firstOfDay = !position || day !== dayFormat.format(new Date(items[position - 1].started_at));
            const selected = item.id === call?.id;
            const playing = selected && playingId === item.id;
            const hasAudio = canHear && canQueueCall(item) && (!selected || currentDetail?.audio_available !== false);
            const title = item.caller_name || (item.caller_number ? fmt.digits(item.caller_number) : "شماره نامشخص");
            const destination = item.dialed_name || (item.dialed_number ? fmt.digits(item.dialed_number) : "نامشخص");
            const status = item.call_type === "answered" ? item.status : item.call_type;
            const direction = item.direction ? directionLabels[item.direction] : undefined;
            return (
              <Fragment key={item.id}>
              {firstOfDay && <li className="sticky top-0 z-10 bg-canvas px-3 py-1 text-center text-xs leading-5 text-[var(--color-neutral)]">{day}</li>}
              <li className={`playlist-status-row ${rowClass} transition-colors hover:bg-[var(--color-selected)] ${selected ? "border-s-[color:var(--color-primary)] bg-[var(--color-selected)]" : "border-s-transparent bg-canvas"}`}>
                <button
                  type="button"
                  className={`${rowContentClass} text-start text-ink focus-visible:outline focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[var(--color-primary)]`}
                  aria-current={selected ? "true" : undefined}
                  disabled={loading}
                  aria-haspopup={desktop ? undefined : "dialog"}
                  onClick={() => {
                    choose(item, hasAudio && !playing);
                    if (!desktop) setDialogOpen(true);
                  }}
                >
                  <span className="flex min-w-0 items-center gap-1 text-sm font-semibold leading-6">
                    {status === "complete" && <span title={STATUS_LABELS.complete} className="h-2 w-2 shrink-0 !rounded-full bg-[var(--badge-success-text)]"><span className="sr-only">{STATUS_LABELS.complete}</span></span>}
                    <span className="sr-only">تماس‌گیرنده</span>
                    <bdi className="truncate" title={title}>{title}</bdi>
                    <span className="shrink-0 text-[var(--color-neutral)]" aria-hidden="true">←</span>
                    <span className="sr-only">مقصد</span>
                    <bdi className="truncate" title={destination}>{destination}</bdi>
                  </span>
                  <span className="mt-1 flex flex-wrap items-center gap-x-1 gap-y-1 text-[11px] leading-5 text-[var(--color-neutral)]">
                    {status !== "complete" && <span className="font-medium" style={{ color: `var(--badge-${statusTone(status)}-text)` }}>{STATUS_LABELS[status] ?? status}</span>}
                    {direction && <span className="whitespace-nowrap">
                      {item.direction === "inbound" && <span aria-hidden="true" className="text-[var(--badge-success-text)]">↙ </span>}
                      {item.direction === "outbound" && <span aria-hidden="true" className="text-[var(--badge-info-text)]">↗ </span>}
                      {direction} ·
                    </span>}
                    <span className="whitespace-nowrap"><span className="sr-only">{day} </span>{fmt.time(item.started_at)} · {fmt.duration(item.duration_ms)}</span>
                    {item.sentiment && <SentimentBadge sentiment={item.sentiment} />}
                  </span>
                </button>
                {contact.button(item)}
                <VoiceCallButton number={item.direction === "outbound" ? item.dialed_number : item.caller_number} />
                {hasAudio && (
                  <button type="button" className={`${rowButtonClass} ${playing ? "text-[var(--color-primary)]" : "text-[var(--color-neutral)] hover:text-ink"}`} disabled={loading} onClick={() => choose(item, true)} aria-label={`${playing ? "مکث" : "پخش"} · ${title}`}>
                    <PlayIcon playing={playing} />
                  </button>
                )}
                {onDelete && <button type="button" className={`${rowButtonClass} text-[var(--color-neutral)] hover:text-rose-600 focus-visible:text-rose-600`} disabled={loading} aria-label={`حذف تماس · ${title}`} title="حذف تماس" onClick={() => onDelete(item)}>
                  <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M3 6h18M8 6V4h8v2m3 0-1 14H6L5 6m5 4v6m4-6v6" /></svg>
                </button>}
                <button type="button" className={`${rowButtonClass} text-[var(--color-neutral)] hover:text-ink`} disabled={loading} aria-label={`مشاهده جزئیات · ${title}`} aria-haspopup={desktop ? undefined : "dialog"} onClick={() => { choose(item); if (!desktop) setDialogOpen(true); }}>
                  <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><path d="m14 5-7 7 7 7" /></svg>
                </button>
              </li>
              </Fragment>
            );
          })}
          {nextCursor && (
            <li ref={sentinel} className="flex min-h-12 items-center gap-2 px-3 text-xs text-[var(--color-neutral)] [overflow-anchor:none]">
              {loadingMore ? (
                <>
                  <ProcessingIndicator label="در حال دریافت موارد بیشتر" />
                  <span aria-hidden="true">در حال دریافت موارد بیشتر…</span>
                </>
              ) : (
                <button type="button" className="min-h-10 text-[var(--color-primary)] underline underline-offset-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--color-primary)] disabled:opacity-40" disabled={loading} onClick={() => void loadMore()}>
                  {loadError ? "تلاش دوباره برای دریافت موارد بیشتر" : "دریافت موارد بیشتر"}
                </button>
              )}
            </li>
          )}
        </ul>
        {canHear && (call || loading) && <div className="shrink-0 border-t border-[color:var(--line)] px-4 py-3">
          {loading && !call && <CompactAudioPlayerSkeleton />}
          {call && <div ref={listPlayer} />}
        </div>}
        {canHear && call && createPortal(<PlaylistAudio
            key={call.id}
            call={call}
            available={canQueueCall(call) ? currentDetail?.audio_available ?? (detailLoading ? undefined : true) : false}
            requested={requestedId === call.id}
            onRequestHandled={() => setRequestedId(null)}
            onPlayingChange={(playing) => setPlayingId(playing ? call.id : null)}
            onEnded={() => {
              const next = nextPlaylistRecording(items, index);
              if (autoNext && next && !loading) choose(next, true);
            }}
          />, playerHost)}
      </aside>
      {desktop && <section className={`relative min-h-0 min-w-0 overflow-y-auto overscroll-contain ${call || loading ? "" : "flex flex-col"}`} aria-label="جزئیات مورد انتخاب‌شده">
        {details ?? (loading ? <CallsPlaylistDetails loading voicemailOnly={voicemailOnly} /> : (
          <>
            <header className={playlistHeaderClass}>
              <h2 className="text-base font-medium text-ink">جزئیات</h2>
            </header>
            <div className="grid min-h-48 flex-1 place-content-center justify-items-center gap-3 p-6 text-center text-sm text-[var(--color-neutral)]">
              <CallStateArt section="conversation" compact />
              <p>برای نمایش جزئیات تماس لطفا یک تماس رو انتخاب کنید</p>
            </div>
          </>
        ))}
      </section>}
      {showDialog && call && (
        <dialog
          ref={dialog}
          onClose={() => setDialogOpen(false)}
          className="fixed inset-x-0 bottom-0 top-auto m-0 h-[92dvh] max-h-none w-full max-w-none overflow-hidden border border-[color:var(--line)] bg-canvas p-0 text-ink backdrop:bg-black/50"
          aria-label="جزئیات مورد انتخاب‌شده"
          dir="rtl"
        >
          <div className="flex h-full min-h-0 flex-col">
            <div className="flex shrink-0 justify-end border-b border-[color:var(--line)] bg-canvas p-2">
              <button type="button" className={playlistButtonClass} onClick={() => dialog.current?.close()}>بستن</button>
            </div>
            <div className="relative min-h-0 flex-1 overflow-y-auto overscroll-contain">
              {details}
            </div>
            {canHear && <div ref={dialogPlayer} className="shrink-0 border-t border-[color:var(--line)] px-4 py-3 pb-[calc(env(safe-area-inset-bottom)+0.75rem)]" />}
          </div>
        </dialog>
      )}
    </div>
  );
}
