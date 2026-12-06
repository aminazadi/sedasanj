import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import { createPortal } from "react-dom";
import { Icon } from "@iconify/react";
import phoneIncomingIcon from "@iconify-icons/lucide/phone-incoming";
import phoneOutgoingIcon from "@iconify-icons/lucide/phone-outgoing";
import calendarClockIcon from "@iconify-icons/lucide/calendar-clock";
import timerIcon from "@iconify-icons/lucide/timer";
import { Link } from "react-router-dom";
import { Skeleton } from "@cbi/web-shared/components/Skeleton";
import { useResource } from "@cbi/web-shared/lib/useResource";
import { fmt, INTENT_LABELS, request, STATUS_LABELS } from "../api";
import { CAN_HEAR_AUDIO, useAuth } from "../auth";
import { canQueueCall, nextPlaylistRecording, selectedPlaylistIndex } from "../lib/callsView.mjs";
import type { CallDetail, CallPage, CallSummary, OperatorScore } from "../types";
import AudioWaveformPlayer from "./AudioWaveformPlayer";
import { buildConversationTurns, CallMetrics, SectionTitle } from "./CallAnalysis";
import FollowUpTaskCard from "./FollowUpTaskCard";
import OperatorCoachSection from "./OperatorCoachSection";
import { CallStateArt } from "./CallStateArt";
import ProcessingIndicator from "./ProcessingIndicator";
import { SENTIMENT_EMOJI, SentimentBadge, StatusBadge, statusTone, TrajectoryBadge } from "./Widgets";

const buttonClass = "inline-flex min-h-10 items-center justify-center gap-2 border border-[color:var(--line)] bg-canvas px-3 text-sm text-ink hover:bg-[var(--color-selected)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--color-primary)] disabled:cursor-not-allowed disabled:opacity-40";
const headerClass = "sticky top-0 z-10 flex h-16 shrink-0 items-center justify-between gap-2 border-b border-[color:var(--line)] bg-canvas px-4";
const directionLabels: Record<string, string> = { inbound: "ورودی", outbound: "خروجی", internal: "داخلی", external: "خارجی" };
const audioErrorCode = "call_playlist_playback_failed";

function PlayIcon({ playing = false }: { playing?: boolean }) {
  return (
    <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" fill="currentColor" aria-hidden="true">
      <path d={playing ? "M6 5h4v14H6zM14 5h4v14h-4z" : "M7 4v16l13-8z"} />
    </svg>
  );
}

function Party({ number, name }: { number: string | null; name?: string | null }) {
  return (
    <>
      <bdi dir="ltr" className="inline-block max-w-full break-all tabular-nums">{number ? fmt.digits(number) : "—"}</bdi>
      {name && name.trim() !== number?.trim() && <span className="mt-0.5 block break-words text-xs font-normal text-[var(--color-neutral)]"><bdi>{name}</bdi></span>}
    </>
  );
}

function PlaylistEmptyState({ section, message, processing = false }: { section: "summary" | "tasks"; message: string; processing?: boolean }) {
  return (
    <div className="flex min-h-36 flex-col items-center justify-center gap-2 px-5 py-6 text-center">
      <CallStateArt section={section} kind={processing ? "processing" : "empty"} compact />
      <p className="max-w-md text-sm leading-6 text-[var(--color-neutral)]" role={processing ? "status" : undefined}>{message}</p>
    </div>
  );
}

function PlaylistDetails({ call, detail }: { call: CallSummary; detail?: CallDetail }) {
  const summary = detail?.insights?.summary || call.summary;
  const insights = detail?.insights;
  const answeredId = detail?.call_type === "answered" ? detail.id : undefined;
  const score = useResource<OperatorScore | null>(
    (signal) => answeredId ? request<OperatorScore | null>(`/v1/calls/${answeredId}/operator-score`, { signal }) : Promise.resolve(null),
    [answeredId, detail?.updated_at],
  );
  const callerSentiment = insights?.sentiment_profile?.voice?.caller.overall.label
    ?? insights?.sentiment_profile?.text?.caller.overall.label ?? call.sentiment;

  return (
    <>
      <header className={headerClass}>
        <h2 className="text-base font-bold text-[var(--color-primary)]">{call.call_type === "voicemail" ? "جزئیات پیام صوتی" : "جزئیات تماس"}</h2>
        <Link className={`${buttonClass} shrink-0 !px-2 text-xs sm:!px-3 sm:text-sm`} to={`/calls/${call.id}`}>مشاهده جزئیات کامل</Link>
      </header>
      <div className="space-y-6 p-4 sm:p-6">
        <dl className="grid grid-cols-2 gap-px border-y border-[color:var(--line)] bg-[color:var(--line)] xl:grid-cols-4">
          {[
            { label: "تماس‌گیرنده", icon: phoneIncomingIcon, value: <Party number={call.caller_number} name={call.caller_name} /> },
            { label: "شماره مقصد", icon: phoneOutgoingIcon, value: <Party number={call.dialed_number} name={call.dialed_name} /> },
            { label: "زمان", icon: calendarClockIcon, value: fmt.dateTime(call.started_at) },
            { label: "مدت", icon: timerIcon, value: fmt.duration(call.duration_ms) },
          ].map(({ label, icon, value }) => (
            <div key={label} className="flex min-w-0 items-start gap-3 bg-canvas px-3 py-5 sm:px-5">
              <span className="flex h-9 w-9 shrink-0 items-center justify-center border border-[color:var(--line)] text-[var(--color-primary)]" aria-hidden="true">
                <Icon icon={icon} className="h-4 w-4" />
              </span>
              <div className="min-w-0 flex-1">
                <dt className="text-xs leading-5 text-[var(--color-neutral)]">{label}</dt>
                <dd className="mt-1 min-w-0 break-words text-base font-medium leading-6 text-ink tabular-nums">{value}</dd>
              </div>
            </div>
          ))}
        </dl>
        <div className="flex flex-wrap items-center gap-2">
          <StatusBadge status={call.call_type === "answered" ? call.status : call.call_type} />
          <SentimentBadge sentiment={callerSentiment} />
          <TrajectoryBadge trajectory={call.sentiment_trajectory} />
          {call.intent && <span className="border border-[color:var(--line)] px-2 py-1 text-xs">{INTENT_LABELS[call.intent] ?? call.intent}</span>}
        </div>
        {detail && (
          <CallMetrics
            call={detail}
            conversationTurns={buildConversationTurns(detail.utterances ?? [])}
            operatorScore={score.data ?? null}
            className="grid gap-3 sm:grid-cols-2 2xl:grid-cols-5"
            sentimentLabel="احساس کاربر"
            sentimentEmoji={callerSentiment ? SENTIMENT_EMOJI[callerSentiment] : undefined}
          />
        )}
        <div className="grid gap-4 2xl:grid-cols-2">
          <section className="card border border-[color:var(--line)]">
            <SectionTitle title="خلاصه تماس" description="چکیده محتوای تماس" />
            {summary ? <p className="whitespace-pre-wrap break-words text-sm leading-7" dir="auto">{summary}</p> : (
              <PlaylistEmptyState section="summary" processing={call.processing} message={call.processing ? "خلاصه در حال آماده‌سازی است…" : "خلاصه‌ای برای این تماس ثبت نشده است."} />
            )}
          </section>
          {detail && (
            <section className="card border border-[color:var(--line)]">
              <SectionTitle title="کارهای قابل پیگیری" />
              {detail.tasks?.length ? <ul className="space-y-2">
                {detail.tasks.map((task) => <FollowUpTaskCard key={task.id} task={task} canEdit={false} showCallLink={false} />)}
              </ul> : <PlaylistEmptyState section="tasks" message="موردی ثبت نشده است." />}
            </section>
          )}
        </div>
        {answeredId && <OperatorCoachSection callId={answeredId} canRegenerate={false} internal={call.direction === "internal"} />}
        {insights?.topics?.length ? (
          <section>
            <h3 className="mb-2 font-medium text-ink">موضوعات</h3>
            <ul className="flex flex-wrap gap-2">
              {insights.topics.map((topic, index) => <li key={index} className="border border-[color:var(--line)] px-2 py-1 text-xs"><bdi>{topic}</bdi></li>)}
            </ul>
          </section>
        ) : null}
        {insights?.action_items?.length ? (
          <section>
            <h3 className="mb-2 font-medium text-ink">اقدام‌های پیشنهادی</h3>
            <ul className="list-disc space-y-1 ps-5 text-sm leading-7">
              {insights.action_items.map((item, index) => <li key={index} dir="auto">{item}</li>)}
            </ul>
          </section>
        ) : null}
      </div>
    </>
  );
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
  const loading = attempt > 0 && !src && !failed;

  useEffect(() => {
    if (!requested || available === undefined) return;
    onRequestHandled();
    if (!available || loading) return;
    if (src && audioRef.current) {
      const audio = audioRef.current;
      if (audio.paused) void audio.play().catch(() => {
        if (audioRef.current === audio) setFailed(true);
      });
      else audio.pause();
    } else {
      setFailed(false);
      setAttempt((value) => value + 1);
    }
  }, [requested, available, loading, src, onRequestHandled]);

  useEffect(() => {
    if (!attempt || available !== true) return;
    const controller = new AbortController();
    const path = `/v1/calls/${call.id}/audio`;
    void request(`${path}/session`, { method: "POST", signal: controller.signal })
      .then(() => {
        if (!controller.signal.aborted) setSrc(`${path}/content`);
      })
      .catch(() => {
        if (!controller.signal.aborted) setFailed(true);
      });
    return () => controller.abort();
  }, [attempt, available, call.id]);

  if (available === false) return <p className="text-xs text-[var(--color-neutral)]">فایل صوتی در دسترس نیست.</p>;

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
          className="audio-play-loading flex h-9 w-9 items-center justify-center bg-[var(--color-primary)] text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)]"
          disabled={loading || available === undefined}
          aria-busy={loading || available === undefined}
          aria-label={loading || available === undefined ? "در حال آماده‌سازی صدا" : "تلاش دوباره برای پخش"}
          onClick={() => { setFailed(false); setAttempt((value) => value + 1); }}
        >
          {loading || available === undefined ? <ProcessingIndicator label="در حال آماده‌سازی صدا" /> : <PlayIcon />}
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
  initialItems, cursor, loadPage, loading, selectedId, onSelect,
}: {
  initialItems: CallSummary[];
  cursor: string | null;
  loadPage: (cursor: string, signal: AbortSignal) => Promise<CallPage>;
  loading: boolean;
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  const { session } = useAuth();
  const canHear = Boolean(session && CAN_HEAR_AUDIO.includes(session.role));
  const [extra, setExtra] = useState<{ items: CallSummary[]; cursor: string | null }>();
  const [loadingMore, setLoadingMore] = useState(false);
  const [loadError, setLoadError] = useState(false);
  const pending = useRef<AbortController | null>(null);
  const list = useRef<HTMLUListElement>(null);
  const sentinel = useRef<HTMLLIElement>(null);
  const nextCursor = extra ? extra.cursor : cursor;
  const items = useMemo(() => {
    const calls = new Map(initialItems.map((item) => [item.id, item]));
    for (const item of extra?.items ?? []) {
      if (!calls.has(item.id)) calls.set(item.id, item);
    }
    return Array.from(calls.values());
  }, [initialItems, extra]);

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
  const [autoNext, setAutoNext] = useState(false);
  const [desktop, setDesktop] = useState(() => window.matchMedia("(min-width: 1280px)").matches);
  const [dialogOpen, setDialogOpen] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);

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
    if (!desktop || !frame) return;
    function measure() {
      if (!frame) return;
      const documentTop = frame.getBoundingClientRect().top + window.scrollY;
      setHeight(Math.max(340, Math.floor(window.innerHeight - documentTop - 24)));
    }
    const observer = new ResizeObserver(measure);
    const main = frame.closest("main");
    main?.querySelectorAll(":scope > *, :scope > * > *").forEach((element) => {
      if (!element.contains(frame)) observer.observe(element);
    });
    window.addEventListener("resize", measure);
    measure();
    return () => {
      observer.disconnect();
      window.removeEventListener("resize", measure);
    };
  }, [desktop]);

  const detailId = desktop || showDialog ? call?.id : undefined;
  const detail = useResource<CallDetail | undefined>(
    (signal) => detailId ? request<CallDetail>(`/v1/calls/${detailId}`, { signal }) : Promise.resolve(undefined),
    [detailId, detailId ? call?.updated_at : undefined],
  );
  const currentDetail = detail.data?.id === call?.id ? detail.data : undefined;

  const detailStatus = (<>
    {call && detail.loading && !currentDetail && <p role="status" className="px-4 pb-4 text-sm text-[var(--color-neutral)] sm:px-6">در حال دریافت جزئیات…</p>}
    {call && detail.error && (
      <div role="alert" className="mx-4 mb-4 flex flex-wrap items-center gap-2 border border-[color:var(--line)] p-3 sm:mx-6">
        <p className="text-sm">دریافت جزئیات ممکن نبود. اتصال را بررسی کنید و دوباره تلاش کنید.</p>
        <button type="button" className={buttonClass} onClick={() => detail.reload()}>تلاش دوباره</button>
      </div>
    )}
  </>);

  function choose(item: CallSummary, play = false) {
    setRequestedId(play ? item.id : null);
    if (item.id !== call?.id) setPlayingId(null);
    if (item.id !== selectedId) onSelect(item.id);
  }

  return (
    <div ref={layout} style={desktop ? { height } : undefined} className="relative grid min-w-0 xl:grid-cols-[clamp(19rem,25%,23rem)_minmax(0,1fr)] xl:grid-rows-[minmax(0,1fr)]" dir="rtl" aria-busy={loading}>
      <aside className="assistant-sidebar flex min-h-0 min-w-0 flex-col border-b border-[color:var(--line)] xl:border-b-0 xl:border-e" aria-label="فهرست پخش">
        <header className={headerClass}>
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
            className={`relative h-6 w-11 shrink-0 border border-[color:var(--line)] transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)] disabled:opacity-50 ${autoNext ? "bg-[var(--color-primary)]" : "bg-[var(--color-neutral)]"}`}
            dir="ltr"
          >
            <span className={`absolute start-px top-px flex h-5 w-5 items-center justify-center bg-white text-[var(--color-primary)] transition-transform ${autoNext ? "translate-x-5" : "translate-x-0"}`} aria-hidden="true">
              <svg viewBox="0 0 24 24" className="h-3.5 w-3.5" fill="currentColor"><path d="M5 5v14l9-7-9-7Zm11 0h3v14h-3z" />{!autoNext && <path d="M3 3 21 21" stroke="currentColor" strokeWidth="2" />}</svg>
            </span>
          </button>
          <span id="playlist-auto-next-tooltip" role="tooltip" className="pointer-events-none absolute end-0 top-full z-30 mt-2 w-max max-w-48 border border-[color:var(--line)] bg-canvas px-2 py-1 text-xs leading-5 text-ink opacity-0 shadow-sm transition-opacity group-hover:opacity-100 group-focus-within:opacity-100">پخش خودکار بعدی</span>
          </span>}
        </header>
        <ul ref={list} className={`max-h-64 flex-1 divide-y divide-[color:var(--line)] overflow-y-auto xl:max-h-none ${!items.length && !loading ? "flex flex-col" : ""}`}>
          {!items.length && (loading ? Array.from({ length: 5 }, (_, index) => (
            <li key={index} aria-hidden="true" className="flex items-center justify-between gap-3 border-s-2 border-transparent px-3 py-2.5">
              <div className="space-y-2">
                <Skeleton className="h-4 w-28" />
                <Skeleton className="h-3 w-36" />
              </div>
              <span className="grid h-10 w-10 place-items-center border border-[color:var(--line)] text-[var(--color-neutral)]"><PlayIcon /></span>
            </li>
          )) : (
            <li className="grid min-h-48 flex-1 place-content-center justify-items-center gap-3 p-6 text-center text-sm text-[var(--color-neutral)]">
              <CallStateArt section="playlist" compact />
              <p>موردی در فهرست پخش نیست.</p>
            </li>
          ))}
          {items.map((item) => {
            const selected = item.id === call?.id;
            const playing = selected && playingId === item.id;
            const hasAudio = canHear && canQueueCall(item) && (!selected || currentDetail?.audio_available !== false);
            const title = item.caller_name || (item.caller_number ? fmt.digits(item.caller_number) : "شماره نامشخص");
            const destination = item.dialed_name || (item.dialed_number ? fmt.digits(item.dialed_number) : "نامشخص");
            const status = item.call_type === "answered" ? item.status : item.call_type;
            const direction = item.direction ? directionLabels[item.direction] : undefined;
            return (
              <li
                key={item.id}
                style={{ "--playlist-status-color": `var(--badge-${statusTone(status)}-text)`, "--playlist-status-soft": `var(--badge-${statusTone(status)}-border)`, borderInlineStartColor: "var(--playlist-border-color)" } as CSSProperties}
                className={`playlist-status-row flex items-center gap-2 border-s-4 pe-3 transition-colors hover:bg-[var(--color-selected)] ${selected ? "bg-[var(--color-selected)]" : "bg-canvas"}`}
              >
                <button
                  type="button"
                  className="min-w-0 flex-1 px-3 py-3 text-start text-ink focus-visible:outline focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-[var(--color-primary)]"
                  aria-current={selected ? "true" : undefined}
                  disabled={loading}
                  aria-haspopup={desktop ? undefined : "dialog"}
                  onClick={() => {
                    choose(item, hasAudio && !playing);
                    if (!desktop) setDialogOpen(true);
                  }}
                >
                  <span className="flex min-w-0 items-center gap-1.5 text-sm font-medium leading-6">
                    <span className="sr-only">تماس‌گیرنده</span>
                    <bdi className="truncate">{title}</bdi>
                    <span className="shrink-0 text-[var(--color-neutral)]" aria-hidden="true">←</span>
                    <span className="sr-only">مقصد</span>
                    <bdi className="truncate">{destination}</bdi>
                  </span>
                  <span className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs leading-5 text-[var(--color-neutral)]">
                    <span className="font-medium text-[color:var(--playlist-status-color)]">{STATUS_LABELS[status] ?? status}</span>
                    {direction && <span>{direction}</span>}
                    <span>{fmt.dateTime(item.started_at)} · {fmt.duration(item.duration_ms)}</span>
                    {item.sentiment && <SentimentBadge sentiment={item.sentiment} />}
                  </span>
                </button>
                {hasAudio && (
                  <button type="button" className={buttonClass} disabled={loading} onClick={() => choose(item, true)} aria-label={`${playing ? "مکث" : "پخش"} · ${title}`}>
                    <PlayIcon playing={playing} />
                  </button>
                )}
              </li>
            );
          })}
          {nextCursor && (
            <li ref={sentinel} className="min-h-px">
              {loadingMore && <p role="status" className="p-3 text-xs text-[var(--color-neutral)]">در حال دریافت موارد بیشتر…</p>}
              {loadError && <button type="button" className={buttonClass} onClick={() => void loadMore()}>تلاش دوباره برای دریافت موارد بیشتر</button>}
            </li>
          )}
        </ul>
        {canHear && <div className="shrink-0 border-t border-[color:var(--line)] p-3">
          {loading && !call && canHear && (
            <div aria-hidden="true" className="flex h-12 items-center gap-1 border border-[color:var(--line)] px-3">
              {Array.from({ length: 28 }, (_, index) => (
                <Skeleton key={index} className="min-w-0 flex-1" style={{ height: 6 + (index * 13) % 28 }} />
              ))}
            </div>
          )}
          {call && <div ref={listPlayer} />}
        </div>}
        {canHear && call && createPortal(<PlaylistAudio
            key={call.id}
            call={call}
            available={canQueueCall(call) ? currentDetail?.audio_available ?? (desktop || showDialog ? undefined : true) : false}
            requested={requestedId === call.id}
            onRequestHandled={() => setRequestedId(null)}
            onPlayingChange={(playing) => setPlayingId(playing ? call.id : null)}
            onEnded={() => {
              const next = nextPlaylistRecording(items, index);
              if (autoNext && next && !loading) choose(next, true);
            }}
          />, playerHost)}
      </aside>
      {desktop && <section className={`min-h-0 min-w-0 xl:overflow-y-auto ${call ? "" : "flex flex-col"}`} aria-label="جزئیات مورد انتخاب‌شده">
        {call ? <PlaylistDetails key={call.id} call={call} detail={currentDetail} /> : (
          <>
            <header className={headerClass}>
              <h2 className="text-base font-medium text-ink">جزئیات</h2>
            </header>
            {loading ? (
              <div className="space-y-6 p-4 sm:p-6" role="status">
                <span className="sr-only">در حال دریافت فهرست پخش…</span>
                <div aria-hidden="true" className="space-y-3 border-b border-[color:var(--line)] pb-4">
                  <Skeleton className="h-5 w-40 max-w-full" />
                  <Skeleton className="h-3 w-28 max-w-full" />
                </div>
                <Skeleton className="h-20 w-full" />
                <Skeleton className="h-4 w-2/3" />
                <Skeleton className="h-4 w-1/2" />
              </div>
            ) : (
              <div className="grid min-h-48 flex-1 place-content-center justify-items-center gap-3 p-6 text-center text-sm text-[var(--color-neutral)]">
                <CallStateArt section="conversation" compact />
                <p>برای نمایش جزئیات تماس لطفا یک تماس رو انتخاب کنید</p>
              </div>
            )}
          </>
        )}
        {detailStatus}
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
              <button type="button" className={buttonClass} onClick={() => dialog.current?.close()}>بستن</button>
            </div>
            <div className="min-h-0 flex-1 overflow-y-auto">
              <PlaylistDetails key={call.id} call={call} detail={currentDetail} />
              {detailStatus}
            </div>
            {canHear && <div ref={dialogPlayer} className="shrink-0 p-3 pb-[env(safe-area-inset-bottom)]" />}
          </div>
        </dialog>
      )}
    </div>
  );
}
