import { ErrorToast, useOptionalToast } from "@cbi/web-shared/components/Toast";
import { PageSizeSelect, PagerArrow } from "@cbi/web-shared/components/PageSizeSelect";
import { useTablePageSize } from "../lib/useTablePagination";
import type { ReactNode } from "react";
import { SkeletonPanel } from "@cbi/web-shared/components/Skeleton";
import { EMPTY_STATE_ART } from "./pageArt";
import { Icon } from "@iconify/react";
import alarmClockIcon from "@iconify-icons/lucide/alarm-clock";
import checkCircleIcon from "@iconify-icons/lucide/circle-check";
import xCircleIcon from "@iconify-icons/lucide/circle-x";
import alertTriangleIcon from "@iconify-icons/lucide/alert-triangle";

import circleIcon from "@iconify-icons/lucide/circle";
import barChartIcon from "@iconify-icons/lucide/chart-no-axes-column";
import bullseyeIcon from "@iconify-icons/lucide/target";
import checkMarkButtonIcon from "@iconify-icons/lucide/circle-check";
import clipboardIcon from "@iconify-icons/lucide/clipboard-list";
import creditCardIcon from "@iconify-icons/lucide/credit-card";
import fireIcon from "@iconify-icons/lucide/flame";
import moneyBagIcon from "@iconify-icons/lucide/circle-dollar-sign";
import robotIcon from "@iconify-icons/lucide/bot";
import stopwatchIcon from "@iconify-icons/lucide/timer";
import telephoneIcon from "@iconify-icons/lucide/phone";
import trophyIcon from "@iconify-icons/lucide/trophy";
import { fmt, SALES_OUTCOME_LABELS, SENTIMENT_LABELS, STATUS_LABELS, TRAJECTORY_LABELS } from "../api";
import type { PartySentiment, SentimentPoint } from "../types";

export interface PipelineStep { label: string; hint: string; statuses: string[] }

const PIPELINE_STEPS: PipelineStep[] = [
  { label: "دریافت و ذخیره", hint: "آماده‌سازی فایل صوتی", statuses: ["received", "reserved", "stored"] },
  { label: "تبدیل گفتار", hint: "پیاده‌سازی مکالمه", statuses: ["transcribing", "transcribed"] },
  { label: "تحلیل هوشمند", hint: "تحلیل لحن، احساس و بینش", statuses: ["emotion_queued", "emotion_analyzing", "analyzing", "analyzed"] },
  { label: "تکمیل گزارش", hint: "ثبت و آماده نمایش", statuses: ["billed", "notified", "complete"] },
];

export function Stat({ title, value, hint, tone }: { title: string; value: string; hint?: string; tone?: string }) {
  const icon = title.includes("دقیقه") || title.includes("SLA")
    ? stopwatchIcon
    : title.includes("اعتبار")
      ? creditCardIcon
      : title.includes("ارزش فروش")
        ? moneyBagIcon
        : title.includes("تماس")
        ? telephoneIcon
        : title.includes("کار")
          ? clipboardIcon
          : title.includes("فرصت داغ")
            ? fireIcon
            : title.includes("فرصت فروش")
              ? bullseyeIcon
              : title.includes("فروش صریح")
                ? robotIcon
                : title.includes("پوشش")
                  ? barChartIcon
                  : title.includes("تبدیل")
                    ? checkMarkButtonIcon
                    : title.includes("کیفیت")
                      ? trophyIcon
                      : alarmClockIcon;
  return (
    <div className="panel-stat-card card py-3">
      <div className="panel-stat-card__head relative z-10 mb-1 flex items-start justify-between gap-3">
        <div className="panel-stat-card__title text-sm font-medium text-slate-600">{title}</div>
        <span className="panel-stat-card__icon flex h-10 w-10 shrink-0 items-center justify-center" aria-hidden="true">
          <Icon icon={icon} className="h-7 w-7 text-[var(--color-primary)]" />
        </span>
      </div>
      <div className={`panel-stat-card__value relative z-10 text-2xl font-extrabold tracking-tight ${tone ?? "text-slate-900"}`}>{value}</div>
      {hint ? <div className="relative z-10 mt-1 text-xs leading-5 text-slate-500">{hint}</div> : null}
    </div>
  );
}

export function Pagination({
  page,
  hasPrevious,
  hasNext,
  total,
  loading = false,
  onPrevious,
  onNext,
}: {
  page: number;
  hasPrevious: boolean;
  hasNext: boolean;
  total?: number;
  loading?: boolean;
  onPrevious: () => void;
  onNext: () => void;
}) {
  const [pageSize, setPageSize] = useTablePageSize();
  return (
    <nav className="table-pager mt-3 flex flex-wrap items-center justify-between gap-3" aria-label="صفحه‌بندی">
      <PageSizeSelect value={pageSize} onChange={setPageSize} />
      <span className="text-xs text-slate-500">صفحه {fmt.int(page)}{typeof total === "number" ? ` · ${fmt.int(total)} مورد` : ""}</span>
      <div className="flex gap-2">
        <button className="inline-flex h-7 w-7 items-center justify-center opacity-60 transition hover:opacity-100 disabled:cursor-not-allowed disabled:opacity-30" type="button" disabled={loading || !hasPrevious} onClick={onPrevious} aria-label="صفحه قبل" title="صفحه قبل"><PagerArrow direction="prev" /></button>
        <button className="inline-flex h-7 w-7 items-center justify-center opacity-60 transition hover:opacity-100 disabled:cursor-not-allowed disabled:opacity-30" type="button" disabled={loading || !hasNext} onClick={onNext} aria-label="صفحه بعد" title="صفحه بعد"><PagerArrow direction="next" /></button>
      </div>
    </nav>
  );
}

const STATUS_TONES: Record<string, string> = {
  missed: "danger",
  no_answer: "danger",
  busy: "warning",
  congestion: "orange",
  failed: "danger",
  canceled: "neutral",
  voicemail: "neutral",
  received: "info",
  reserved: "violet",
  stored: "info",
  transcribing: "info",
  transcribed: "info",
  correcting: "violet",
  emotion_queued: "violet",
  emotion_analyzing: "violet",
  analyzing: "warning",
  analyzed: "success",
  billed: "success",
  notified: "success",
  complete: "success",
  no_speech: "neutral",
  failed_retryable: "orange",
  failed_terminal: "danger",
};

export function statusTone(status: string): string {
  return Object.hasOwn(STATUS_TONES, status) ? STATUS_TONES[status] : "neutral";
}

export function statusIcon(tone: string) {
  switch (tone) {
    case "success":
    case "info":
      return checkCircleIcon;
    case "danger":
      return xCircleIcon;
    case "warning":
    case "orange":
      return alertTriangleIcon;
    default:
      return circleIcon;
  }
}

export function StatusBadge({ status }: { status: string }) {
  const tone = statusTone(status);
  return <span className={`badge badge-${tone}`}><Icon icon={statusIcon(tone)} className="h-3 w-3" aria-hidden="true" />{STATUS_LABELS[status] ?? status}</span>;
}

export function ProcessingCard({
  status,
  progressPct,
  detail,
  title = "مسیر تحلیل تماس",
  steps = PIPELINE_STEPS,
}: {
  status: string;
  progressPct: number;
  detail: string | null;
  /** Card heading and step list; the defaults describe the call pipeline. */
  title?: string;
  steps?: PipelineStep[];
}) {
  const failed = status.startsWith("failed");
  const current = steps.findIndex((step) => step.statuses.includes(status));
  const complete = status === "complete";
  const safeProgress = complete ? 100 : Math.max(0, Math.min(progressPct, 100));
  const activeIndex =
    current >= 0 ? current : failed ? Math.min(steps.length - 1, Math.max(0, Math.floor(safeProgress / (100 / steps.length)))) : 0;
  return (
    <section className="processing-card-dots card overflow-hidden !p-0">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4">
        <div>
          <div className="mb-1 flex items-center gap-2">
            <h2 className="font-bold text-slate-800">{title}</h2>
          </div>
          <p className="text-xs text-slate-500">
            {detail || STATUS_LABELS[status] || status}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span
            className={`!rounded-md px-3 py-1 text-xs font-semibold ${
              failed
                ? "bg-rose-50 text-rose-700"
                : complete
                  ? "bg-emerald-50 text-emerald-700"
                  : "bg-[var(--color-canvas)] text-[var(--color-primary)]"
            }`}
          >
            {failed ? "نیازمند بررسی" : complete ? "تحلیل کامل شد" : "در حال پردازش"}
          </span>
          <span className="min-w-10 text-left text-sm font-bold tabular-nums text-slate-700">
            {fmt.percent(safeProgress)}
          </span>
        </div>
      </div>
      <ol className="grid gap-0 px-4 py-5 sm:grid-cols-4 sm:px-6">
        {steps.map((step, index) => {
          const done = complete || activeIndex > index;
          const connectorReached = complete || index < activeIndex;
          const active = !complete && activeIndex === index;
          return (
            <li
              key={step.label}
              className="relative flex min-h-16 items-start gap-3 pb-4 last:pb-0 sm:block sm:min-h-0 sm:px-2 sm:pb-0 sm:text-center"
            >
              {index < steps.length - 1 ? (
                <>
                  <span className="absolute right-[15px] top-4 h-full w-0.5 bg-neutral/30 sm:hidden" aria-hidden="true">
                    <span className="block w-full bg-primary-solid transition-[height] duration-700" style={{ height: connectorReached ? "100%" : "0%" }} />
                  </span>
                  <span className="absolute right-1/2 top-[15px] hidden h-0.5 w-full bg-neutral/30 sm:block" aria-hidden="true">
                    <span className="absolute right-0 block h-full bg-primary-solid transition-[width] duration-700" style={{ width: connectorReached ? "100%" : "0%" }} />
                  </span>
                </>
              ) : null}
              <span
                className={`relative z-10 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border-2 font-bold transition-colors sm:mx-auto sm:mb-3 ${done ? "text-xl leading-none" : "text-xs"} ${
                  done
                    ? "border-emerald-500 bg-primary-solid text-white"
                    : active
                      ? failed
                        ? "border-rose-500 bg-rose-500 text-white"
                        : "border-[var(--color-primary)] bg-[var(--color-primary)] text-white"
                      : "border-slate-200 bg-canvas text-slate-400"
                }`}
              >
                {done ? "✓" : fmt.int(index + 1)}
              </span>
              <span className="block pt-0.5 sm:pt-0">
                <span
                  className={`block text-sm font-semibold ${
                    done
                      ? "text-emerald-700"
                      : active
                        ? failed
                          ? "text-rose-700"
                          : "text-[var(--color-primary)]"
                        : "text-slate-400"
                  }`}
                >
                  {step.label}
                </span>
                <span className="mt-1 block text-[11px] leading-5 text-slate-400">{step.hint}</span>
              </span>
            </li>
          );
        })}
      </ol>
    </section>
  );
}

export const SENTIMENT_EMOJI: Record<string, string> = { angry: "😡", sad: "😢", neutral: "😐", satisfied: "🙂", happy: "😄" };

export function SentimentBadge({ sentiment }: { sentiment: string | null }) {
  if (!sentiment) return <span className="text-slate-400">—</span>;
  const tones: Record<string, string> = { angry: "danger", sad: "orange", neutral: "neutral", satisfied: "info", happy: "success" };
  return <span className={`badge badge-${tones[sentiment] ?? "neutral"}`}><span aria-hidden="true">{SENTIMENT_EMOJI[sentiment] ?? "😐"}</span>{SENTIMENT_LABELS[sentiment] ?? sentiment}</span>;
}

export function OutcomeBadge({ outcome }: { outcome: string }) {
  const tones: Record<string, string> = { won: "success", lost: "danger", follow_up: "warning", interested: "info", not_qualified: "orange", unknown: "neutral" };
  const tone = tones[outcome] ?? "neutral";
  return <span className={`badge badge-${tone}`}><Icon icon={statusIcon(tone)} className="h-3 w-3" aria-hidden="true" />{SALES_OUTCOME_LABELS[outcome] ?? outcome}</span>;
}

export function TrajectoryBadge({ trajectory }: { trajectory: string | null | undefined }) {
  if (!trajectory) return null;
  const tone =
    trajectory === "improved"
      ? "badge-success"
      : trajectory === "worsened"
        ? "badge-danger"
        : "badge-neutral";
  const mark = trajectory === "improved" ? "↑" : trajectory === "worsened" ? "↓" : "→";
  return (
    <span className={`badge ${tone}`}>
      {mark} {TRAJECTORY_LABELS[trajectory] ?? trajectory}
    </span>
  );
}

function PointLabel({ point }: { point: SentimentPoint }) {
  return (
    <span className="inline-flex flex-col items-center gap-1">
      <SentimentBadge sentiment={point.label} />
      <span className="text-[11px] tabular-nums text-slate-400">{fmt.percent(point.score * 100)}</span>
    </span>
  );
}

export function PartySentimentCard({
  title,
  party,
}: {
  title: string;
  party: PartySentiment | null | undefined;
}) {
  if (!party) {
    return (
      <div className="rounded-lg border border-slate-100 bg-slate-50 p-3">
        <h3 className="mb-2 font-semibold">{title}</h3>
        <p className="text-sm text-slate-400">گفتاری برای این کانال ثبت نشده است.</p>
      </div>
    );
  }
  const deltaLabel = `${party.delta > 0 ? "+" : ""}${party.delta.toLocaleString("fa-IR", {
    maximumFractionDigits: 2,
  })}`;
  return (
    <div className="rounded-lg border border-slate-100 bg-slate-50 p-3">
      <div className="mb-3 flex items-center justify-between gap-2">
        <h3 className="font-semibold">{title}</h3>
        <TrajectoryBadge trajectory={party.trajectory} />
      </div>
      <dl className="grid grid-cols-3 gap-2 text-center text-sm">
        <div>
          <dt className="mb-2 text-xs text-slate-500">شروع</dt>
          <dd>
            <PointLabel point={party.start} />
          </dd>
        </div>
        <div>
          <dt className="mb-2 text-xs text-slate-500">کل مکالمه</dt>
          <dd>
            <PointLabel point={party.overall} />
          </dd>
        </div>
        <div>
          <dt className="mb-2 text-xs text-slate-500">پایان</dt>
          <dd>
            <PointLabel point={party.end} />
          </dd>
        </div>
      </dl>
      <p className="mt-3 text-center text-xs text-slate-500">تغییر احساس: {deltaLabel}</p>
    </div>
  );
}

export function ErrorBox({ message, className = "", transient = false }: { message: string | null; className?: string; transient?: boolean }) {
  const notify = useOptionalToast();
  if (transient && notify) return <ErrorToast message={message} />;
  if (!message) return null;
  return (
    <div className={`mb-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-2 text-sm text-rose-700 ${className}`} role={notify ? undefined : "alert"}>
      <ErrorToast message={message} />
      {message}
    </div>
  );
}

/** Generic placeholder for pages without their own skeleton. The brand logo is only for the first load (RouteLoadingOverlay). */
export function Loading() {
  return <SkeletonPanel />;
}

export function Empty({ children = "موردی یافت نشد." }: { children?: ReactNode }) {
  return <div className="panel-empty"><img className="panel-empty__art" src={EMPTY_STATE_ART} alt="" aria-hidden="true" loading="lazy" decoding="async" /><strong className="text-sm text-slate-700">{children}</strong><p className="mt-1 max-w-xs text-xs leading-6 text-slate-500">با ثبت داده‌های بیشتر، جزئیات این بخش نمایش داده می‌شود.</p></div>;
}

export function SummaryCell({ summary }: { summary: string | null }) {
  const text = summary ?? "—";
  return (
    <td className="max-w-sm truncate" title={summary ?? undefined}>
      {text}
    </td>
  );
}
