import { useEffect, useRef, useState, type ReactNode } from "react";
import { useSearchParams } from "react-router-dom";
import { useResource } from "@cbi/web-shared/lib/useResource";
import { Skeleton, SkeletonRegion } from "@cbi/web-shared/components/Skeleton";
import { fmt, request } from "../api";
import { isOrgAdmin, useAuth } from "../auth";
import MarkdownMessage from "./MarkdownMessage";
import { SectionTitle } from "./CallAnalysis";
import { CallStateArt, type CallStateKind } from "./CallStateArt";
import { ErrorBox } from "./Widgets";
import type { CoachDimension, CoachIssue, CoachPattern, CoachSeverity, OperatorCoach } from "../types";

const POLL_MS = 3000;
const COACH_LOADING_LABEL = "در حال بارگذاری مربی";

const SEVERITY_LABELS: Record<CoachSeverity, string> = { high: "اثر زیاد", medium: "اثر متوسط", low: "اثر کم" };
const SEVERITY_BAR: Record<CoachSeverity, string> = { high: "bg-rose-600", medium: "bg-amber-500", low: "bg-slate-400" };
const SEVERITY_TONE: Record<CoachSeverity, string> = {
  high: "bg-rose-50 text-rose-700",
  medium: "bg-amber-50 text-amber-700",
  low: "bg-slate-100 text-slate-600",
};
const SEVERITY_RANK: Record<CoachSeverity, number> = { high: 3, medium: 2, low: 1 };
const PATTERN_LABELS: Record<CoachPattern, string> = { new: "جدید", recurring: "تکراری", improving: "در حال بهبود" };
const PATTERN_TONE: Record<CoachPattern, string> = {
  new: "bg-slate-100 text-slate-600",
  recurring: "bg-rose-50 text-rose-700",
  improving: "bg-emerald-50 text-emerald-700",
};
const DIMENSION_LABELS: Record<string, string> = {
  opening: "شروع و معرفی",
  listening: "گوش‌دادن فعال",
  empathy: "همدلی",
  discovery: "کشف نیاز",
  clarity: "شفافیت پاسخ",
  ownership: "مسئولیت‌پذیری",
  objection: "مدیریت اعتراض",
  closing: "جمع‌بندی و گام بعدی",
  tone: "لحن",
};
const SKIP_MESSAGES: Record<string, string> = {
  disabled: "مربی ارتباط با مشتری در تنظیمات غیرفعال است.",
  not_answered: "این تماس پاسخ داده نشده است، پس تحلیل مربی ندارد.",
  no_transcript: "متن این تماس هنوز آماده نیست.",
  too_short: "تماس برای تحلیل مربی بسیار کوتاه بود.",
  no_operator_speech: "در این تماس صدای اپراتور تشخیص داده نشد.",
  call_missing: "اطلاعات تحلیل این تماس کامل نیست.",
};

function scoreTone(score: number): string {
  if (score >= 75) return "bg-[var(--color-primary)]";
  if (score >= 50) return "bg-amber-500";
  return "bg-rose-600";
}

function CoachState({ kind, message, children }: { kind: CallStateKind; message: string; children?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center gap-2 bg-slate-50 px-5 py-6 text-center">
      <CallStateArt section="coach" kind={kind} compact />
      <p
        className={`max-w-md text-sm leading-6 ${kind === "failed" ? "text-[color:var(--color-rust)]" : "text-slate-500"}`}
        role={kind === "empty" ? undefined : "status"}
      >
        {message}
      </p>
      {children}
    </div>
  );
}

function Chip({ className, children }: { className: string; children: string }) {
  return <span className={`inline-flex h-6 items-center !rounded-md px-2 text-xs font-medium ${className}`}>{children}</span>;
}

function DimensionBar({ item }: { item: CoachDimension }) {
  const label = DIMENSION_LABELS[item.key] ?? item.label_fa ?? item.key;
  return (
    <li className="border border-[color:var(--line)] bg-canvas p-3">
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-sm font-medium text-slate-800">{label}</span>
        <span className="text-sm font-bold text-slate-700" dir="ltr">
          {item.score === null ? "—" : fmt.int(item.score)}
        </span>
      </div>
      <div className="mt-2 h-2 bg-[var(--color-canvas)]" role="img" aria-label={`${label}: ${item.score ?? "نامشخص"}`}>
        {item.score === null ? null : <div className={`h-2 ${scoreTone(item.score)}`} style={{ width: `${item.score}%` }} />}
      </div>
      {item.verdict ? <p className="mt-2 text-xs leading-6 text-slate-500">{item.verdict}</p> : null}
    </li>
  );
}

function IssueCard({ issue, index }: { issue: CoachIssue; index: number }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(issue.better_phrase);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  }
  return (
    <li className="flex border border-[color:var(--line)] bg-canvas">
      <span className={`w-1 shrink-0 ${SEVERITY_BAR[issue.severity]}`} aria-hidden="true" />
      <div className="min-w-0 flex-1 space-y-3 p-4">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="font-bold text-slate-800">
            {fmt.int(index + 1)}. {issue.title}
          </h3>
          <Chip className={SEVERITY_TONE[issue.severity]}>{SEVERITY_LABELS[issue.severity]}</Chip>
          <Chip className={PATTERN_TONE[issue.pattern]}>{PATTERN_LABELS[issue.pattern]}</Chip>
          {issue.dimension && DIMENSION_LABELS[issue.dimension] ? (
            <Chip className="bg-[var(--color-canvas)] text-slate-600">{DIMENSION_LABELS[issue.dimension]}</Chip>
          ) : null}
        </div>
        {issue.pattern_note ? <p className="text-xs leading-6 text-slate-500">{issue.pattern_note}</p> : null}
        <blockquote className="border-r-4 border-[var(--color-accent)] bg-[var(--color-canvas)] px-3 py-2 text-sm leading-7 text-slate-700">
          «{issue.evidence_quote}»
          {issue.turn_ref ? <span className="mr-2 text-xs text-slate-400">{issue.turn_ref}</span> : null}
        </blockquote>
        {issue.why_it_hurts ? <p className="text-sm leading-7 text-slate-600">{issue.why_it_hurts}</p> : null}
        {issue.better_phrase ? (
          <div className="border border-[rgb(var(--color-primary-rgb)/0.4)] bg-[rgb(var(--color-primary-rgb)/0.05)] p-3">
            <div className="flex items-start justify-between gap-3">
              <p className="text-sm font-medium leading-7 text-[color:var(--color-primary-dark)]">{issue.better_phrase}</p>
              <button type="button" className="btn-ghost h-8 shrink-0 px-2 py-0 text-xs" onClick={copy}>
                {copied ? "کپی شد" : "کپی جمله"}
              </button>
            </div>
          </div>
        ) : null}
      </div>
    </li>
  );
}

function BulletList({ title, items }: { title: string; items: string[] }) {
  if (items.length === 0) return null;
  return (
    <div className="border border-[color:var(--line)] bg-canvas p-4">
      <h3 className="mb-2 font-bold text-slate-800">{title}</h3>
      <ul className="space-y-2 text-sm leading-7 text-slate-600">
        {items.map((item) => (
          <li key={item} className="flex gap-2">
            <span className="mt-2 h-1.5 w-1.5 shrink-0 bg-[var(--color-primary)]" aria-hidden="true" />
            <span>{item}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function averageScore(dimensions: CoachDimension[]): number | null {
  const scores = dimensions.map((item) => item.score).filter((value): value is number => value !== null);
  if (scores.length === 0) return null;
  return Math.round(scores.reduce((sum, value) => sum + value, 0) / scores.length);
}

/** Circular gauge; the ring colour follows the same thresholds as the dimension bars. */
function ScoreRing({ score }: { score: number | null }) {
  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  const color = score === null ? "var(--color-accent)" : score >= 75 ? "var(--color-primary)" : score >= 50 ? "#F59E0B" : "#E11D48";
  return (
    <svg viewBox="0 0 128 128" className="mx-auto h-32 w-32 shrink-0" role="img" aria-label={`امتیاز کلی ارتباط: ${score ?? "نامشخص"}`}>
      <circle cx="64" cy="64" r={radius} fill="none" stroke="var(--color-canvas)" strokeWidth="12" />
      <circle cx="64" cy="64" r="40" fill="none" stroke="var(--color-accent)" strokeOpacity="0.5" strokeDasharray="2 5" />
      {score === null ? null : (
        <circle
          cx="64" cy="64" r={radius} fill="none" stroke={color} strokeWidth="12" strokeLinecap="butt"
          strokeDasharray={`${(circumference * score) / 100} ${circumference}`} transform="rotate(-90 64 64)"
        />
      )}
      <text x="64" y="68" textAnchor="middle" fontSize="30" fontWeight="700" fill="var(--ink)">{score === null ? "—" : fmt.int(score)}</text>
      <text x="64" y="88" textAnchor="middle" fontSize="10" fill="var(--ink-soft)">امتیاز کلی</text>
    </svg>
  );
}

/** Radar of the scored dimensions; needs at least three axes to form a shape. */
function DimensionRadar({ items }: { items: CoachDimension[] }) {
  const axes = items.filter((item) => item.score !== null);
  if (axes.length < 3) return null;
  const size = 300;
  const center = size / 2;
  const radius = 96;
  const point = (index: number, ratio: number): [number, number] => {
    const angle = (Math.PI * 2 * index) / axes.length - Math.PI / 2;
    return [center + Math.cos(angle) * radius * ratio, center + Math.sin(angle) * radius * ratio];
  };
  const ring = (ratio: number) => axes.map((_, index) => point(index, ratio).join(",")).join(" ");
  const shape = axes.map((item, index) => point(index, (item.score ?? 0) / 100).join(",")).join(" ");
  return (
    <svg viewBox={`0 0 ${size} ${size}`} className="mx-auto h-64 w-full max-w-[22rem]" role="img" aria-label="نمودار رادار ابعاد ارتباط">
      {[0.25, 0.5, 0.75, 1].map((ratio) => (
        <polygon key={ratio} points={ring(ratio)} fill={ratio === 1 ? "var(--color-canvas)" : "none"} stroke="var(--color-accent)" strokeOpacity="0.6" />
      ))}
      {axes.map((item, index) => {
        const [x, y] = point(index, 1);
        const [lx, ly] = point(index, 1.2);
        const label = DIMENSION_LABELS[item.key] ?? item.label_fa ?? item.key;
        return (
          <g key={item.key}>
            <line x1={center} y1={center} x2={x} y2={y} stroke="var(--color-accent)" strokeOpacity="0.5" />
            <text x={lx} y={ly} textAnchor="middle" dominantBaseline="middle" fontSize="10" fill="var(--ink-soft)">{label}</text>
          </g>
        );
      })}
      <polygon points={shape} fill="var(--color-primary)" fillOpacity="0.28" stroke="var(--color-primary)" strokeWidth="2" />
      {axes.map((item, index) => {
        const [x, y] = point(index, (item.score ?? 0) / 100);
        return <rect key={item.key} x={x - 3} y={y - 3} width="6" height="6" fill="var(--color-primary)" />;
      })}
    </svg>
  );
}

function StatTile({ value, label, tone }: { value: number; label: string; tone: string }) {
  return (
    <div className="border border-[color:var(--line)] bg-canvas px-3 py-3 text-center">
      <p className={`text-2xl font-bold ${tone}`}>{fmt.int(value)}</p>
      <p className="mt-1 text-xs text-slate-500">{label}</p>
    </div>
  );
}

/** Full coaching report, shown in a modal so the call page stays a graphic summary. */
function CoachDetailDialog({ coach, open, onClose }: { coach: OperatorCoach; open: boolean; onClose: () => void }) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const result = coach.result;

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  if (!result) return null;
  const scored = result.dimensions.filter((item) => item.score !== null || item.verdict);
  return (
    <dialog
      ref={dialogRef}
      className="coach-dialog"
      aria-label="تفصیل تحلیل مربی"
      onCancel={(event) => { event.preventDefault(); onClose(); }}
      onClick={(event) => { if (event.target === dialogRef.current) onClose(); }}
    >
      {open ? (
        <div dir="rtl" className="coach-dialog-body">
          <div className="coach-dialog-head">
            <h2 className="font-bold text-slate-800">تفصیل تحلیل مربی</h2>
            <button type="button" className="btn-ghost h-8 px-3 py-0 text-xs" onClick={onClose}>بستن</button>
          </div>
          <div className="space-y-5 p-4 sm:p-5">
            <div className="border border-[color:var(--line)] p-4 sm:p-5">
              <div className="mt-1 text-sm leading-8 text-slate-700">
                <MarkdownMessage content={result.narrative} />
              </div>
            </div>
            {scored.length > 0 ? (
              <ul className="grid gap-3 sm:grid-cols-2">
                {scored.map((item) => (
                  <DimensionBar key={item.key} item={item} />
                ))}
              </ul>
            ) : null}
            {result.issues.length > 0 ? (
              <ul className="space-y-3">
                {result.issues.map((issue, index) => (
                  <IssueCard key={`${issue.title}-${index}`} issue={issue} index={index} />
                ))}
              </ul>
            ) : (
              <p className="bg-[var(--color-canvas)] px-4 py-4 text-sm text-slate-600">مشکل قابل‌اتکایی با شاهد در این تماس پیدا نشد.</p>
            )}
            <div className="grid gap-3 lg:grid-cols-2">
              <BulletList title="نقاط قوت" items={result.strengths.map((item) => (item.evidence_quote ? `${item.title} — «${item.evidence_quote}»` : item.title))} />
              <BulletList title="فرصت‌های از دست‌رفته" items={result.missed_opportunities} />
              <BulletList title="تمرین برای تماس بعدی" items={result.next_call_drills} />
            </div>
          </div>
        </div>
      ) : null}
    </dialog>
  );
}

function CoachBody({ coach }: { coach: OperatorCoach }) {
  const [searchParams, setSearchParams] = useSearchParams();
  const open = searchParams.get("coach") === "detail";
  function setOpen(next: boolean) {
    const params = new URLSearchParams(searchParams);
    if (next) params.set("coach", "detail");
    else params.delete("coach");
    setSearchParams(params, { replace: true });
  }
  const result = coach.result;
  if (!result) return null;
  if (result.insufficient_evidence) {
    return (
      <CoachState
        kind="empty"
        message={`شواهد این تماس برای تحلیل دقیق مربی کافی نبود.${result.insufficient_reason ? ` ${result.insufficient_reason}` : ""}`}
      />
    );
  }
  const score = averageScore(result.dimensions);
  const topIssue = [...result.issues].sort((a, b) => SEVERITY_RANK[b.severity] - SEVERITY_RANK[a.severity])[0];
  return (
    <div className="space-y-4">
      <div className="border border-[color:var(--line)] p-4 sm:p-5">
        <div className="grid items-center gap-4 md:grid-cols-[auto_1fr_minmax(15rem,22rem)]">
          <ScoreRing score={score} />
          <div className="min-w-0">
            <div className="flex flex-wrap items-start gap-2">
              <p className="text-lg font-bold leading-8 text-slate-900">{result.headline}</p>
              {result.confidence === "low" ? <Chip className="bg-amber-50 text-amber-700">اطمینان پایین</Chip> : null}
            </div>
            {topIssue ? (
              <p className="mt-2 flex items-start gap-2 text-sm leading-7 text-slate-600">
                <span className={`mt-2.5 h-2 w-2 shrink-0 ${SEVERITY_BAR[topIssue.severity]}`} aria-hidden="true" />
                <span>مهم‌ترین نکته: {topIssue.title}</span>
              </p>
            ) : null}
          </div>
          <DimensionRadar items={result.dimensions} />
        </div>
      </div>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <StatTile value={result.issues.length} label="نکتهٔ قابل‌بهبود" tone="text-rose-700" />
        <StatTile value={result.strengths.length} label="نقطهٔ قوت" tone="text-[var(--color-primary)]" />
        <StatTile value={result.missed_opportunities.length} label="فرصت از دست‌رفته" tone="text-amber-600" />
        <StatTile value={result.next_call_drills.length} label="تمرین پیشنهادی" tone="text-slate-700" />
      </div>
      <div className="flex justify-end">
        <button type="button" className="btn h-10 px-5 py-0 text-sm" onClick={() => setOpen(true)}>مشاهدهٔ تفصیل تحلیل</button>
      </div>
      <CoachDetailDialog coach={coach} open={open} onClose={() => setOpen(false)} />
    </div>
  );
}

function coachTitle(internal: boolean) {
  return internal ? "مربی همکاری با همکار" : "مربی ارتباط با مشتری";
}

function coachDescription(internal: boolean) {
  return internal
    ? "پیشنهادهای دقیق و مبتنی بر مکالمه برای بهتر شدن همکاری و ارتباط با همکار"
    : "پیشنهادهای دقیق و مبتنی بر مکالمه برای بهتر شدن ارتباط اپراتور با مشتری";
}

function CoachReportSkeleton() {
  return (
    <div className="space-y-4" aria-hidden="true">
      <div className="grid items-center gap-4 border border-[color:var(--line)] p-4 sm:p-5 md:grid-cols-[auto_1fr_minmax(15rem,22rem)]">
        <Skeleton className="mx-auto h-32 w-32" />
        <div className="space-y-3">
          <Skeleton className="h-5 w-4/5" />
          <Skeleton className="h-4 w-2/3" />
        </div>
        <Skeleton className="hidden h-36 w-full md:block" />
      </div>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {Array.from({ length: 4 }, (_, index) => (
          <div key={index} className="grid justify-items-center gap-2 border border-[color:var(--line)] px-3 py-3">
            <Skeleton className="h-8 w-8" />
            <Skeleton className="h-4 w-20 max-w-full" />
          </div>
        ))}
      </div>
      <Skeleton className="ms-auto h-10 w-40 max-w-full" />
    </div>
  );
}

export function OperatorCoachSkeleton({ internal = false }: { internal?: boolean }) {
  return (
    <section className="card overflow-visible" aria-hidden="true">
      <SectionTitle title={coachTitle(internal)} description={coachDescription(internal)} />
      <CoachReportSkeleton />
    </section>
  );
}

export default function OperatorCoachSection({ callId, canRegenerate, internal = false }: { callId: string; canRegenerate: boolean; internal?: boolean }) {
  const { session } = useAuth();
  const resource = useResource<OperatorCoach | null>(
    (signal) => request<OperatorCoach | null>(`/v1/calls/${callId}/operator-coach`, { signal }),
    [callId],
  );
  const [actionError, setActionError] = useState<string | null>(null);
  const [requesting, setRequesting] = useState(false);
  const coach = resource.data ?? null;
  const pending = coach?.status === "queued" || coach?.status === "running";
  const { reload } = resource;

  useEffect(() => {
    if (!pending) return undefined;
    const timer = window.setInterval(() => reload({ silent: true }), POLL_MS);
    return () => window.clearInterval(timer);
  }, [pending, reload]);

  async function regenerate() {
    setRequesting(true);
    setActionError(null);
    try {
      await request(`/v1/calls/${callId}/operator-coach/regenerate`, { method: "POST" });
      reload({ silent: true });
    } catch (reason) {
      setActionError(reason instanceof Error ? reason.message : "درخواست انجام نشد؛ دوباره تلاش کنید.");
    } finally {
      setRequesting(false);
    }
  }

  const showOperator = isOrgAdmin(session?.role) && coach?.operator_label && coach.operator_label !== "—";
  const description = showOperator
    ? `${internal ? "پیشنهادهای دقیق برای بهتر شدن همکاری با همکار" : "پیشنهادهای دقیق برای بهتر شدن ارتباط با مشتری"} — ${coach?.operator_label}`
    : coachDescription(internal);

  return (
    <section className="card overflow-visible" aria-live="polite">
      <SectionTitle title={coachTitle(internal)} description={description} action={canRegenerate && coach && !pending ? (
          <button type="button" className="btn-ghost inline-flex h-9 items-center px-3 py-0 text-xs" disabled={requesting} onClick={regenerate}>
            {requesting ? "در حال ارسال…" : "تحلیل دوباره"}
          </button>
      ) : null} />
      <ErrorBox message={actionError ?? resource.error} />
      {resource.status === "initial" ? (
        <SkeletonRegion label={COACH_LOADING_LABEL}>
          <CoachReportSkeleton />
        </SkeletonRegion>
      ) : coach === null ? (
        <CoachState kind="empty" message="هنوز تحلیل مربی برای این تماس انجام نشده است. پس از پایان تحلیل تماس، خودکار انجام می‌شود.">
          {canRegenerate ? (
            <button type="button" className="btn h-9 px-3 py-0 text-xs" disabled={requesting} onClick={regenerate}>
              {requesting ? "در حال ارسال…" : "درخواست تحلیل مربی"}
            </button>
          ) : null}
        </CoachState>
      ) : pending ? (
        <CoachState kind="processing" message="مربی در حال بررسی مکالمه و سابقهٔ اپراتور است؛ معمولاً چند دقیقه طول می‌کشد." />
      ) : coach.status === "skipped" ? (
        <CoachState kind="empty" message={SKIP_MESSAGES[coach.skip_reason ?? ""] ?? "برای این تماس تحلیل مربی انجام نشد."} />
      ) : coach.status === "failed" ? (
        <CoachState kind="failed" message={`تحلیل مربی ناموفق بود. ${coach.error_detail ?? ""} با «تحلیل دوباره» دوباره تلاش کنید؛ اگر تکرار شد، مدیر سیستم تنظیمات مدل مربی را بررسی کند.`}>
          {coach.error_code ? <p className="text-xs text-slate-400" dir="ltr">{coach.error_code}</p> : null}
        </CoachState>
      ) : (
        <CoachBody coach={coach} />
      )}
    </section>
  );
}
