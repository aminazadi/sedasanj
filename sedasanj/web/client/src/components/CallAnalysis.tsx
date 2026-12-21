import type { ReactNode } from "react";
import { Icon } from "@iconify/react";
import alarmClockIcon from "@iconify-icons/lucide/alarm-clock";
import barChartIcon from "@iconify-icons/lucide/chart-no-axes-column";
import bullseyeIcon from "@iconify-icons/lucide/target";
import repeatButtonIcon from "@iconify-icons/lucide/refresh-cw";
import starIcon from "@iconify-icons/lucide/star";
import { Skeleton, SkeletonRegion } from "@cbi/web-shared/components/Skeleton";
import { fmt, INTENT_LABELS } from "../api";
import type { CallDetail, OperatorScore, Utterance } from "../types";

const TURN_MERGE_GAP_MS = 1200;

function cleanTranscriptText(value: string): string {
  return value.replace(/\s+/g, " ").trim();
}

export function buildConversationTurns(utterances: Utterance[]): Utterance[] {
  const ordered = [...utterances].sort(
    (left, right) => left.t_start_ms - right.t_start_ms || left.channel - right.channel,
  );
  const turns: Utterance[] = [];
  for (const utterance of ordered) {
    const text = cleanTranscriptText(utterance.text);
    if (!text) continue;
    const current = { ...utterance, text };
    const previous = turns.at(-1);
    if (
      previous &&
      previous.channel === current.channel &&
      current.t_start_ms <= previous.t_end_ms + TURN_MERGE_GAP_MS
    ) {
      const overlaps = current.t_start_ms <= previous.t_end_ms;
      const mergedText =
        overlaps && (current.text === previous.text || previous.text.endsWith(current.text))
          ? previous.text
          : overlaps && current.text.startsWith(previous.text)
            ? current.text
            : `${previous.text} ${current.text}`;
      turns[turns.length - 1] = {
        ...previous,
        t_end_ms: Math.max(previous.t_end_ms, current.t_end_ms),
        text: mergedText,
      };
    } else {
      turns.push(current);
    }
  }
  return turns;
}

export function intervalUnionDuration(utterances: Utterance[]): number {
  const intervals = utterances
    .map((item) => [Math.max(0, item.t_start_ms), Math.max(item.t_start_ms, item.t_end_ms)] as const)
    .filter(([start, end]) => end > start)
    .sort((left, right) => left[0] - right[0] || left[1] - right[1]);
  let total = 0;
  let start = 0;
  let end = 0;
  for (const interval of intervals) {
    if (interval[0] > end) {
      total += Math.max(0, end - start);
      [start, end] = interval;
    } else {
      end = Math.max(end, interval[1]);
    }
  }
  return total + Math.max(0, end - start);
}

export function MetricCard({
  label,
  value,
  hint,
  icon,
  interactive = true,
  className = "",
}: {
  label: ReactNode;
  value: ReactNode;
  hint: ReactNode;
  icon: ReactNode;
  interactive?: boolean;
  className?: string;
}) {
  return (
    <div className={`call-metric-card p-4 ${interactive ? "transition duration-300 hover:-translate-y-0.5" : ""} ${className}`}>
      <div className="relative z-10 mb-3 flex items-start justify-between gap-3">
        <span className="text-xs font-medium text-slate-600">{label}</span>
        <span className="flex h-14 w-14 items-center justify-center" aria-hidden="true">
          {icon}
        </span>
      </div>
      <div className="relative z-10 text-2xl font-extrabold tracking-tight text-slate-900">{value}</div>
      <p className="relative z-10 mt-1 text-[11px] leading-5 text-slate-500">{hint}</p>
    </div>
  );
}

const voicemailMetricsClass = "grid gap-3 sm:grid-cols-2";

export function CallMetricsSkeleton({ voicemail, className }: { voicemail: boolean; className: string }) {
  return (
    <div className={voicemail ? voicemailMetricsClass : className} aria-hidden="true">
      {Array.from({ length: voicemail ? 2 : 5 }, (_, index) => (
        <MetricCard
          key={index}
          label={<Skeleton className="mt-1 h-3 w-20 max-w-full" />}
          icon={<Skeleton className="h-9 w-9" />}
          value={<Skeleton className="h-8 w-12" />}
          hint={<Skeleton className="h-5 w-28 max-w-full" />}
        />
      ))}
    </div>
  );
}

export function SectionTitle({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="mb-5 flex flex-wrap items-start justify-between gap-3">
      <div>
        <h2 className="font-bold text-slate-800">{title}</h2>
        {description ? <p className="mt-1 text-xs text-slate-400">{description}</p> : null}
      </div>
      {action}
    </div>
  );
}

export function CallMetrics({
  call, conversationTurns, callerDuration, agentDuration, operatorScore, operatorScoreLoading = false,
  className = "grid gap-3 sm:grid-cols-2 xl:grid-cols-5", sentimentLabel = "امتیاز احساس", sentimentEmoji,
}: {
  call: CallDetail;
  conversationTurns: Utterance[];
  callerDuration?: number;
  agentDuration?: number;
  operatorScore: OperatorScore | null;
  operatorScoreLoading?: boolean;
  className?: string;
  sentimentLabel?: string;
  sentimentEmoji?: string;
}) {
  const speechDuration = callerDuration !== undefined && agentDuration !== undefined
    ? callerDuration + agentDuration
    : conversationTurns.reduce((sum, turn) => sum + Math.max(0, turn.t_end_ms - turn.t_start_ms), 0);
  const averageTurnDuration = conversationTurns.length ? Math.round(speechDuration / conversationTurns.length) : 0;
  const speechCoverage = call.duration_ms
    ? Math.min(100, Math.round(intervalUnionDuration(conversationTurns) / call.duration_ms * 100))
    : 0;
  const insights = call.insights;
  const sentimentScore = insights?.sentiment_score;
  const isAnsweredCall = call.call_type === "answered";
  const isVoicemail = call.call_type === "voicemail";

  return isAnsweredCall ? <section className={className}>
        <MetricCard label="مدت کل تماس" value={fmt.duration(call.duration_ms)} hint="از شروع تا پایان مکالمه" icon={<Icon icon={alarmClockIcon} className="h-9 w-9 text-[var(--color-primary)]" />} />
        <MetricCard
          label="نوبت‌های گفت‌وگو"
          value={fmt.int(conversationTurns.length)}
          hint={`میانگین هر نوبت ${fmt.duration(averageTurnDuration)}`}
          icon={<Icon icon={repeatButtonIcon} className="h-9 w-9 text-[var(--color-primary)]" />}
        />
        <MetricCard
          label="پوشش گفتار"
          value={fmt.percent(speechCoverage)}
          hint="نسبت گفتار تشخیص‌داده‌شده به تماس"
          icon={<Icon icon={barChartIcon} className="h-9 w-9 text-[var(--color-primary)]" />}
        />
        <MetricCard
          label={sentimentLabel}
          value={sentimentScore == null ? "—" : fmt.percent(sentimentScore * 100)}
          hint={insights?.intent ? (INTENT_LABELS[insights.intent] ?? insights.intent) : "قصد تماس نامشخص"}
          icon={sentimentEmoji ? <span className="text-3xl leading-none">{sentimentEmoji}</span> : <Icon icon={bullseyeIcon} className="h-9 w-9 text-[var(--color-primary)]" />}
        />
        <MetricCard
          label="امتیاز عملکرد"
          value={operatorScoreLoading ? (
            <SkeletonRegion label="در حال بارگذاری امتیاز عملکرد">
              <Skeleton className="h-8 w-12" />
            </SkeletonRegion>
          ) : operatorScore?.total_score == null ? "—" : fmt.decimal(operatorScore.total_score)}
          hint={operatorScoreLoading ? <Skeleton className="h-5 w-20" /> : operatorScore?.status === "succeeded" ? operatorScore.operator_label : "در حال ارزیابی"}
          icon={<Icon icon={starIcon} className="h-9 w-9 text-[var(--color-primary)]" />}
        />
      </section> : isVoicemail ? <section className={voicemailMetricsClass}>
        <MetricCard label="مدت پیام" value={fmt.duration(call.duration_ms)} hint="مدت فایل پیام‌گیر صوتی" icon={<Icon icon={alarmClockIcon} className="h-9 w-9 text-[var(--color-primary)]" />} />
        <MetricCard label="بخش‌های پیاده‌سازی‌شده" value={fmt.int(conversationTurns.length)} hint="تعداد بخش‌های متن پیام" icon={<Icon icon={barChartIcon} className="h-9 w-9 text-[var(--color-primary)]" />} />
      </section> : null;
}
