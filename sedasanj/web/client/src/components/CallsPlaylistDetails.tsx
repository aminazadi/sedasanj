import { Icon } from "@iconify/react";
import phoneIncomingIcon from "@iconify-icons/lucide/phone-incoming";
import phoneOutgoingIcon from "@iconify-icons/lucide/phone-outgoing";
import calendarClockIcon from "@iconify-icons/lucide/calendar-clock";
import timerIcon from "@iconify-icons/lucide/timer";
import { Link } from "react-router-dom";
import { Skeleton } from "@cbi/web-shared/components/Skeleton";
import { useResource } from "@cbi/web-shared/lib/useResource";
import { buildConversationTurns, CallMetrics, CallMetricsSkeleton, MetricCard, SectionTitle } from "./CallAnalysis";
import FollowUpTaskCard from "./FollowUpTaskCard";
import OperatorCoachSection, { OperatorCoachSkeleton } from "./OperatorCoachSection";
import { CallStateArt } from "./CallStateArt";
import { fmt, INTENT_LABELS, request } from "../api";
import type { CallDetail, CallSummary, OperatorScore } from "../types";
import { SENTIMENT_EMOJI, SentimentBadge, StatusBadge, TrajectoryBadge } from "./Widgets";

export const playlistButtonClass = "inline-flex min-h-10 items-center justify-center gap-2 border border-[color:var(--line)] bg-canvas px-3 text-sm text-ink hover:bg-[var(--color-selected)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--color-primary)] disabled:cursor-not-allowed disabled:opacity-40";
export const playlistHeaderClass = "sticky top-0 z-10 flex h-16 shrink-0 items-center justify-between gap-2 border-b border-[color:var(--line)] bg-canvas px-4";
const metricsClass = "grid gap-3 sm:grid-cols-2 2xl:grid-cols-5";

function PlaylistEmptyState({ section, message, processing = false }: { section: "summary" | "tasks"; message: string; processing?: boolean }) {
  return (
    <div className="flex min-h-36 flex-col items-center justify-center gap-2 px-5 py-6 text-center">
      <CallStateArt section={section} kind={processing ? "processing" : "empty"} compact />
      <p className="max-w-md text-sm leading-6 text-[var(--color-neutral)]" role={processing ? "status" : undefined}>{message}</p>
    </div>
  );
}

function PlaylistSummarySkeleton() {
  return (
    <div className="space-y-3 py-1.5" aria-hidden="true">
      <Skeleton className="h-4 w-full" />
      <Skeleton className="h-4 w-11/12" />
      <Skeleton className="h-4 w-full" />
      <Skeleton className="h-4 w-7/12" />
    </div>
  );
}

function PlaylistTasksSkeleton() {
  return (
    <ul className="space-y-2" aria-hidden="true">
      {Array.from({ length: 2 }, (_, index) => (
        <li key={index} className="flex items-start gap-3 border border-[color:var(--line)] px-3 py-2.5">
          <Skeleton className="mt-0.5 h-6 w-6 shrink-0" />
          <div className="min-w-0 flex-1 space-y-2">
            <Skeleton className="h-4 w-5/6" />
            <div className="flex flex-wrap gap-2">
              <Skeleton className="h-4 w-8" />
              <Skeleton className="h-3 w-28 max-w-full" />
            </div>
            <Skeleton className="h-3 w-20" />
          </div>
        </li>
      ))}
    </ul>
  );
}

export default function CallsPlaylistDetails({
  call, detail, loading, voicemailOnly = false, onRetry,
}: {
  call?: CallSummary;
  detail?: CallDetail;
  loading: boolean;
  voicemailOnly?: boolean;
  onRetry?: () => void;
}) {
  const summary = detail?.insights?.summary || call?.summary;
  const insights = detail?.insights;
  const answered = call?.call_type === "answered";
  const answeredId = detail?.call_type === "answered" ? detail.id : undefined;
  const voicemail = call ? call.call_type === "voicemail" : voicemailOnly;
  const hasAnalysis = !call || answered || voicemail;
  const score = useResource<OperatorScore | null | undefined>(
    (signal) => answeredId ? request<OperatorScore | null>(`/v1/calls/${answeredId}/operator-score`, { signal }) : Promise.resolve(undefined),
    [answeredId, detail?.updated_at],
  );
  const callerSentiment = insights?.sentiment_profile?.voice?.caller.overall.label
    ?? insights?.sentiment_profile?.text?.caller.overall.label ?? call?.sentiment ?? null;

  return (
    <>
      <header className={playlistHeaderClass}>
        <h2 className="text-base font-bold text-[var(--color-primary)]">{voicemail ? "جزئیات پیام صوتی" : "جزئیات تماس"}</h2>
        {call ? (
          <Link className={`${playlistButtonClass} shrink-0 !px-2 text-xs sm:!px-3 sm:text-sm`} to={`/calls/${call.id}`}>مشاهده جزئیات کامل</Link>
        ) : <Skeleton className="h-10 w-36 shrink-0" />}
      </header>
      <div className="space-y-6 p-4 sm:p-6">
        {loading && <span className="sr-only" role="status">در حال دریافت جزئیات…</span>}
        {onRetry && (
          <div role="alert" className="flex flex-wrap items-center gap-2 border border-[color:var(--line)] p-3">
            <p className="text-sm">دریافت جزئیات ممکن نبود. اتصال را بررسی کنید و دوباره تلاش کنید.</p>
            <button type="button" className={playlistButtonClass} onClick={onRetry}>تلاش دوباره</button>
          </div>
        )}
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <MetricCard
            interactive={false}
            className="call-identity-card"
            label="تماس‌گیرنده"
            icon={<Icon icon={phoneIncomingIcon} className="h-9 w-9 text-[var(--color-primary)]" />}
            value={call ? <bdi dir="ltr" className="inline-block max-w-full break-all tabular-nums">{call.caller_number ? fmt.digits(call.caller_number) : "—"}</bdi> : <Skeleton className="h-8 w-24 max-w-full" />}
            hint={call
              ? call.caller_name && call.caller_name.trim() !== call.caller_number?.trim() && <bdi>{call.caller_name}</bdi>
              : <Skeleton className="h-5 w-16" />}
          />
          <MetricCard
            interactive={false}
            className="call-identity-card"
            label="شماره مقصد"
            icon={<Icon icon={phoneOutgoingIcon} className="h-9 w-9 text-[var(--color-primary)]" />}
            value={call ? <bdi dir="ltr" className="inline-block max-w-full break-all tabular-nums">{call.dialed_number ? fmt.digits(call.dialed_number) : "—"}</bdi> : <Skeleton className="h-8 w-24 max-w-full" />}
            hint={call
              ? call.dialed_name && call.dialed_name.trim() !== call.dialed_number?.trim() && <bdi>{call.dialed_name}</bdi>
              : <Skeleton className="h-5 w-16" />}
          />
          <MetricCard
            interactive={false}
            className="call-identity-card"
            label="زمان"
            icon={<Icon icon={calendarClockIcon} className="h-9 w-9 text-[var(--color-primary)]" />}
            value={call ? fmt.time(call.started_at) : <Skeleton className="h-8 w-16 max-w-full" />}
            hint={call ? fmt.date(call.started_at) : <Skeleton className="h-5 w-24" />}
          />
          <MetricCard
            interactive={false}
            className="call-identity-card"
            label="مدت"
            icon={<Icon icon={timerIcon} className="h-9 w-9 text-[var(--color-primary)]" />}
            value={call ? fmt.duration(call.duration_ms) : <Skeleton className="h-8 w-12" />}
            hint={null}
          />
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {call ? (
            <>
              <StatusBadge status={call.call_type === "answered" ? call.status : call.call_type} />
              <SentimentBadge sentiment={callerSentiment} />
              <TrajectoryBadge trajectory={call.sentiment_trajectory} />
              {call.intent && <span className="border border-[color:var(--line)] px-2 py-1 text-xs">{INTENT_LABELS[call.intent] ?? call.intent}</span>}
            </>
          ) : (
            <>
              <Skeleton className="h-6 w-14" />
              <Skeleton className="h-6 w-16" />
              <Skeleton className="h-6 w-12" />
              <Skeleton className="h-6 w-20" />
            </>
          )}
        </div>
        {detail ? (
          <CallMetrics
            call={detail}
            conversationTurns={buildConversationTurns(detail.utterances ?? [])}
            operatorScore={score.data ?? null}
            operatorScoreLoading={score.loading && score.data === undefined}
            className={metricsClass}
            sentimentLabel="احساس کاربر"
            sentimentEmoji={callerSentiment ? SENTIMENT_EMOJI[callerSentiment] : undefined}
          />
        ) : loading && hasAnalysis && <CallMetricsSkeleton voicemail={voicemail} className={metricsClass} />}
        <div className="grid gap-4 2xl:grid-cols-2">
          <section className="card border border-[color:var(--line)]">
            <SectionTitle title="خلاصه تماس" description="چکیده محتوای تماس" />
            {summary ? <p className="whitespace-pre-wrap break-words text-sm leading-7" dir="auto">{summary}</p> : loading ? (
              <PlaylistSummarySkeleton />
            ) : (
              <PlaylistEmptyState section="summary" processing={call?.processing} message={call?.processing ? "خلاصه در حال آماده‌سازی است…" : "خلاصه‌ای برای این تماس ثبت نشده است."} />
            )}
          </section>
          {(detail || loading) && (
            <section className="card border border-[color:var(--line)]">
              <SectionTitle title="کارهای قابل پیگیری" />
              {loading ? <PlaylistTasksSkeleton /> : detail?.tasks?.length ? <ul className="space-y-2">
                {detail.tasks.map((task) => <FollowUpTaskCard key={task.id} task={task} canEdit={false} showCallLink={false} />)}
              </ul> : <PlaylistEmptyState section="tasks" message="موردی ثبت نشده است." />}
            </section>
          )}
        </div>
        {answeredId ? <OperatorCoachSection callId={answeredId} canRegenerate={false} internal={call?.direction === "internal"} />
          : loading && (answered || (!call && !voicemail)) && <OperatorCoachSkeleton internal={call?.direction === "internal"} />}
        {loading && hasAnalysis ? (
          <section aria-hidden="true">
            <h3 className="mb-2 font-medium text-ink">موضوعات</h3>
            <div className="flex flex-wrap gap-2">
              <Skeleton className="h-6 w-20" />
              <Skeleton className="h-6 w-14" />
              <Skeleton className="h-6 w-24" />
            </div>
          </section>
        ) : insights?.topics?.length ? (
          <section>
            <h3 className="mb-2 font-medium text-ink">موضوعات</h3>
            <ul className="flex flex-wrap gap-2">
              {insights.topics.map((topic, index) => <li key={index} className="border border-[color:var(--line)] px-2 py-1 text-xs"><bdi>{topic}</bdi></li>)}
            </ul>
          </section>
        ) : null}
        {loading && hasAnalysis ? (
          <section aria-hidden="true">
            <h3 className="mb-2 font-medium text-ink">اقدام‌های پیشنهادی</h3>
            <div className="space-y-3 ps-5">
              <Skeleton className="h-4 w-3/4" />
              <Skeleton className="h-4 w-2/3" />
            </div>
          </section>
        ) : insights?.action_items?.length ? (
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
