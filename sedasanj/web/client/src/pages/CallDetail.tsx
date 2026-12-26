import { presentTranscript } from "../lib/callTranscript";
import { useToast } from "@cbi/web-shared/components/Toast";
import { buildConversationTurns, CallMetrics, SectionTitle } from "../components/CallAnalysis";
import TaskCreateDialog from "../components/TaskCreateDialog";
import { createPortal } from "react-dom";
import { useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { MobileHeaderActionsContext } from "../components/Layout";
import DocumentActionIcon from "../components/DocumentActionIcon";
import { useChartColors } from "@cbi/web-shared/lib/theme";
import { Icon } from "@iconify/react";
import telephoneIcon from "@iconify-icons/lucide/phone";
import {
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fmt, request, STATUS_LABELS } from "../api";
import VoiceCallButton from "../components/voice/VoiceCallButton";
import { CAN_EDIT_TASKS, CAN_HEAR_AUDIO, isOrgAdmin, useAuth } from "../auth";
import FollowUpTaskCard from "../components/FollowUpTaskCard";
import OperatorCoachSection from "../components/OperatorCoachSection";
import ProcessingIndicator from "../components/ProcessingIndicator";
import AudioWaveformPlayer from "../components/AudioWaveformPlayer";
import ConversationBubble from "../components/ConversationBubble";
import ConfirmDialog from "../components/ConfirmDialog";
import OverflowMenu from "../components/OverflowMenu";
import ProcessingTimeline from "../components/ProcessingTimeline";
import CallProcessingError from "../components/CallProcessingError";
import {
  ErrorBox,
  OutcomeBadge,
  ProcessingCard,
  SentimentBadge,
  StatusBadge,
  TrajectoryBadge,
} from "../components/Widgets";
import type { AsrTranscriptRevision, CallDetail, CorrectionStatus, DualPartySentiment, FollowUpTask, OperatorScore } from "../types";
import { downloadTextFile } from "../utils/download";
import { CallStateArt, type CallStateKind, type CallStateSection } from "../components/CallStateArt";

const NER_LABELS: Record<string, string> = {
  persons: "افراد",
  dates: "تاریخ‌ها",
  amounts: "مبالغ",
  phone_numbers: "شماره‌ها",
  organizations: "سازمان‌ها",
};

const DIRECTION_LABELS: Record<string, string> = {
  inbound: "ورودی",
  outbound: "خروجی",
  internal: "داخلی",
};

/** Phone number with the phonebook title (when there is one) above it. */
function CallParty({ number, name }: { number: string | null; name?: string | null }) {
  return (
    <span className="inline-flex flex-col items-start leading-tight">
      {name ? <bdi className="block w-full text-right text-sm font-bold sm:text-base">{name}</bdi> : null}
      <bdi dir="ltr">{number ? fmt.digits(number) : "—"}</bdi>
    </span>
  );
}

function CopyIcon({ checked = false }: { checked?: boolean }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" className="h-4 w-4">
      {checked ? <path d="m5 12 4 4L19 6" /> : <><rect x="9" y="9" width="11" height="11" rx="2" /><path d="M15 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h3" /></>}
    </svg>
  );
}

function clampScore(value: number | undefined): number {
  return Math.round(Math.max(0, Math.min(1, value ?? 0)) * 100);
}

function EmptyState({
  icon,
  message,
  state = "empty",
  compact = false,
  className = "",
}: {
  icon: CallStateSection;
  compact?: boolean;
  message: string;
  state?: CallStateKind;
  className?: string;
}) {
  return (
    <div className={`flex flex-col items-center justify-center gap-2 bg-slate-50 px-5 py-6 text-center ${className}`}>
      <CallStateArt section={icon} kind={state} compact={compact} />
      <p className={`max-w-md text-sm leading-6 ${state === "failed" ? "text-[color:var(--color-rust)]" : "text-slate-400"}`} role={state === "empty" ? undefined : "status"}>{message}</p>
    </div>
  );
}

function ActionTooltip({ label, children }: { label: string; children: ReactNode }) {
  return (
    <span className="group relative inline-flex">
      {children}
      <span
        className="pointer-events-none absolute bottom-full left-1/2 z-50 mb-2 hidden w-max max-w-52 -translate-x-1/2 border border-[color:var(--line)] bg-[var(--color-canvas)] px-2.5 py-1.5 text-[11px] font-normal leading-5 text-ink shadow-lg group-hover:block group-focus-within:block"
        role="tooltip"
      >
        {label}
      </span>
    </span>
  );
}

const CALL_ACTION_CLASS = "call-action flex h-10 w-10 items-center justify-center border border-[color:var(--line)] bg-canvas text-[color:var(--ink)] transition hover:bg-[var(--color-accent)] hover:text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)] disabled:cursor-not-allowed disabled:opacity-40";

function CircularAudioProgress({ progress }: { progress: number | null }) {
  const radius = 8;
  const circumference = 2 * Math.PI * radius;
  if (progress === null) return <ProcessingIndicator label="در حال بارگذاری صدا" />;
  const normalizedProgress = Math.max(0, Math.min(100, progress));

  return (
    <svg
      className="h-6 w-6 -rotate-90"
      viewBox="0 0 24 24"
      role="progressbar"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={progress}
    >
      <circle cx="12" cy="12" r={radius} fill="none" stroke="currentColor" strokeOpacity="0.2" strokeWidth="2.5" />
      <circle
        cx="12"
        cy="12"
        r={radius}
        fill="none"
        stroke="currentColor"
        strokeWidth="2.5"
        strokeLinecap="round"
        strokeDasharray={circumference}
        strokeDashoffset={circumference * (1 - normalizedProgress / 100)}
      />
    </svg>
  );
}

function SkeletonLine({ className = "" }: { className?: string }) {
  return <span className={`skeleton block ${className}`} aria-hidden="true" />;
}

function CallDetailSkeleton() {
  return (
    <div className="call-detail-skeleton space-y-5" aria-busy="true" aria-live="polite">
      <div className="flex items-center justify-center gap-2 rounded-xl border border-blue-100 bg-brand-50 px-4 py-3 text-sm font-medium text-brand-700">
        <span className="h-2 w-2 animate-pulse rounded-full bg-brand-500" />
        درحال استخراج اطلاعات ...
      </div>

      <section className="card relative overflow-hidden p-5 sm:p-6">
        <div className="absolute inset-x-0 top-0 h-1 bg-slate-200" />
        <div className="mb-5 flex items-center justify-between border-b border-slate-100 pb-4">
          <SkeletonLine className="h-3 w-36" />
          <SkeletonLine className="h-6 w-24" />
        </div>
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <div className="flex items-center gap-3">
            <span className="h-12 w-12 shrink-0 animate-pulse rounded-2xl bg-slate-200" />
            <div className="space-y-3">
              <SkeletonLine className="h-3 w-24" />
              <SkeletonLine className="h-6 w-64 max-w-[65vw]" />
              <SkeletonLine className="h-3 w-48 max-w-[55vw]" />
            </div>
          </div>
          <div className="flex gap-2">
            <SkeletonLine className="h-9 w-32" />
            <SkeletonLine className="h-9 w-24" />
            <SkeletonLine className="hidden h-9 w-16 sm:block" />
          </div>
        </div>
      </section>

      <section className="card overflow-hidden !p-0">
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
          <div className="space-y-2">
            <SkeletonLine className="h-4 w-32" />
            <SkeletonLine className="h-3 w-44" />
          </div>
          <SkeletonLine className="h-7 w-24" />
        </div>
        <div className="h-1 bg-slate-100" />
        <div className="grid gap-4 px-4 py-5 sm:grid-cols-4 sm:px-6">
          {[0, 1, 2, 3].map((step) => (
            <div key={step} className="flex items-center gap-3 sm:block sm:text-center">
              <span className="h-8 w-8 shrink-0 animate-pulse rounded-full bg-slate-200 sm:mx-auto sm:mb-3 sm:block" />
              <div className="w-full space-y-2 sm:flex sm:flex-col sm:items-center">
                <SkeletonLine className="h-3 w-24" />
                <SkeletonLine className="h-2.5 w-28" />
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="grid gap-3 grid-cols-2 xl:grid-cols-4">
        {[0, 1, 2, 3].map((item) => (
          <div key={item} className="rounded-xl border border-slate-200 bg-canvas p-4 shadow-sm">
            <div className="mb-3 flex items-start justify-between">
              <SkeletonLine className="h-3 w-24" />
              <span className="h-9 w-9 animate-pulse rounded-xl bg-slate-200" />
            </div>
            <SkeletonLine className="h-7 w-20" />
            <SkeletonLine className="mt-2 h-2.5 w-32" />
          </div>
        ))}
      </section>

      <section className="grid gap-4 xl:grid-cols-5">
        <div className="card xl:col-span-3">
          <div className="mb-5 flex items-start justify-between">
            <div className="space-y-2">
              <SkeletonLine className="h-4 w-36" />
              <SkeletonLine className="h-3 w-64 max-w-[55vw]" />
            </div>
            <SkeletonLine className="h-8 w-24" />
          </div>
          <div className="flex h-64 items-end gap-3 border-b border-r border-slate-100 px-4 pb-3">
            {[38, 62, 46, 75, 58, 82, 66].map((height, index) => (
              <span key={index} className="flex-1 animate-pulse rounded-t-lg bg-slate-200" style={{ height: `${height}%` }} />
            ))}
          </div>
          <div className="mt-4 grid gap-2 sm:grid-cols-2">
            <SkeletonLine className="h-10 w-full rounded-xl" />
            <SkeletonLine className="h-10 w-full rounded-xl" />
          </div>
        </div>
        <div className="card xl:col-span-2">
          <div className="space-y-2">
            <SkeletonLine className="h-4 w-28" />
            <SkeletonLine className="h-3 w-48" />
          </div>
          <div className="flex h-64 items-center justify-center">
            <span className="h-44 w-44 animate-pulse rounded-full border-[28px] border-slate-200" />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <SkeletonLine className="h-16 w-full rounded-xl" />
            <SkeletonLine className="h-16 w-full rounded-xl" />
          </div>
        </div>
      </section>

      <section className="card">
        <div className="mb-5 space-y-2">
          <SkeletonLine className="h-4 w-28" />
          <SkeletonLine className="h-3 w-56" />
        </div>
        <div className="flex h-52 items-end gap-2 border-b border-slate-100 px-2">
          {[42, 68, 34, 78, 52, 88, 46, 64, 38, 72, 55, 84].map((height, index) => (
            <span key={index} className="flex-1 animate-pulse rounded-t bg-slate-200" style={{ height: `${height}%` }} />
          ))}
        </div>
      </section>

      <section className="grid items-stretch gap-4 lg:grid-cols-3">
        <div className="card h-full lg:col-span-2">
          <div className="mb-5 space-y-2">
            <SkeletonLine className="h-4 w-28" />
            <SkeletonLine className="h-3 w-48" />
          </div>
          <div className="space-y-4 rounded-xl border border-slate-100 bg-slate-50 p-4">
            {["ml-auto w-4/5", "mr-auto w-3/4", "ml-auto w-2/3", "mr-auto w-5/6"].map((width, index) => (
              <div key={index} className={`rounded-2xl border border-slate-100 bg-canvas p-4 ${width}`}>
                <SkeletonLine className="mb-3 h-2.5 w-20" />
                <SkeletonLine className="mb-2 h-3 w-full" />
                <SkeletonLine className="h-3 w-4/5" />
              </div>
            ))}
          </div>
        </div>
        <aside className="space-y-4">
          {["h-44", "h-32", "h-48"].map((height, index) => (
            <div key={index} className={`card ${height}`}>
              <SkeletonLine className="mb-5 h-4 w-32" />
              <div className="space-y-3">
                <SkeletonLine className="h-3 w-full" />
                <SkeletonLine className="h-3 w-5/6" />
                <SkeletonLine className="h-3 w-2/3" />
              </div>
            </div>
          ))}
        </aside>
      </section>
    </div>
  );
}

function sentimentChartData(profile: DualPartySentiment | null | undefined) {
  if (!profile?.caller) return [];
  const timeline = [
    ...profile.caller.timeline.map((window) => ({ window, party: "مشتری" as const })),
    ...(profile.agent?.timeline ?? []).map((window) => ({ window, party: "اپراتور" as const })),
  ];
  if (timeline.length) {
    const points = new Map<number, { stage: string; مشتری?: number; اپراتور?: number }>();
    for (const { window, party } of timeline) {
      const midpointSeconds = Math.round((window.t_start_ms + window.t_end_ms) / 2000);
      const point = points.get(midpointSeconds) ?? {
        stage: fmt.digits(
          `${String(Math.floor(midpointSeconds / 60)).padStart(2, "0")}:${String(midpointSeconds % 60).padStart(2, "0")}`,
        ),
      };
      point[party] = clampScore(window.valence);
      points.set(midpointSeconds, point);
    }
    return [...points.entries()].sort(([left], [right]) => left - right).map(([, point]) => point);
  }
  const pointValence = (point: { label: string; score: number }) => {
    const base: Record<string, number> = {
      angry: 0,
      sad: 0.25,
      neutral: 0.5,
      satisfied: 0.75,
      happy: 1,
    };
    return clampScore(0.5 + ((base[point.label] ?? 0.5) - 0.5) * point.score);
  };
  return [
    {
      stage: "شروع",
      مشتری: pointValence(profile.caller.start),
      اپراتور: profile.agent ? pointValence(profile.agent.start) : undefined,
    },
    {
      stage: "میانگین",
      مشتری: pointValence(profile.caller.overall),
      اپراتور: profile.agent ? pointValence(profile.agent.overall) : undefined,
    },
    {
      stage: "پایان",
      مشتری: pointValence(profile.caller.end),
      اپراتور: profile.agent ? pointValence(profile.agent.end) : undefined,
    },
  ];
}

export default function CallDetailPage() {
  const chart = useChartColors();
  const SPEAKER_COLORS = [chart.primary, chart.secondary];
  const { callId } = useParams<{ callId: string }>();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const transcriptView = searchParams.get("transcript") === "raw" ? "raw" : "final";
  const selectedTranscriptVersion = searchParams.get("transcriptVersion");
  const { session } = useAuth();
  const mobileHeaderActionsEl = useContext(MobileHeaderActionsContext);
  const [isMobile, setIsMobile] = useState(() => typeof window !== "undefined" && typeof window.matchMedia === "function" && window.matchMedia("(max-width: 1023px)").matches);
  useEffect(() => {
    if (typeof window === "undefined") return;
    const media = window.matchMedia("(max-width: 1023px)");
    const handler = (event: MediaQueryListEvent) => setIsMobile(event.matches);
    media.addEventListener("change", handler);
    return () => media.removeEventListener("change", handler);
  }, []);
  const [call, setCall] = useState<CallDetail | null>(null);
  const [creatingTask, setCreatingTask] = useState(false);
  useEffect(() => setCreatingTask(false), [callId]);
  const [transcriptVersions, setTranscriptVersions] = useState<AsrTranscriptRevision[]>([]);
  const [operatorScore, setOperatorScore] = useState<OperatorScore | null>(null);
  const [error, setError] = useState<string | null>(null);
  const notify = useToast();
  const [reload, setReload] = useState(0);
  const [sentimentSource, setSentimentSource] = useState<"text" | "voice">("voice");
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [audioLoading, setAudioLoading] = useState(false);
  const [correctionLoading, setCorrectionLoading] = useState(false);
  const [processingActionLoading, setProcessingActionLoading] = useState(false);
  const [copiedTurnId, setCopiedTurnId] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [deleteConfirmationOpen, setDeleteConfirmationOpen] = useState(false);
  const audioRef = useRef<HTMLAudioElement>(null);

  useEffect(() => {
    setAudioUrl(null);
    setAudioLoading(false);
    audioRef.current?.pause();
    audioRef.current?.removeAttribute("src");
  }, [callId]);

  useEffect(() => {
    const controller = new AbortController();
    const options = { signal: controller.signal };
    let timer: number | undefined;
    let processing = true;
    let hasCall = false;
    let versions: AsrTranscriptRevision[] = [];
    let previousStatus: string | undefined;

    async function load() {
      try {
        const data = await request<CallDetail>(`/v1/calls/${callId}`, options);
        if (controller.signal.aborted) return;
        hasCall = true;
        setCall(data);
        const hasAudioAnalysis = data.call_type === "answered" || data.call_type === "voicemail";
        const versionActive = versions.some((item) => ["queued", "running"].includes(item.status));
        const statusChanged = previousStatus !== data.status;
        if (hasAudioAnalysis && (statusChanged || versionActive)) {
          versions = await request<AsrTranscriptRevision[]>(
            `/v1/calls/${callId}/transcript-versions`,
            options,
          ).catch(() => versions);
          if (controller.signal.aborted) return;
          setTranscriptVersions(versions);
        }
        if (!hasAudioAnalysis) setTranscriptVersions([]);
        if (data.call_type !== "answered") {
          setOperatorScore(null);
        } else if (statusChanged && !data.processing) {
          void request<OperatorScore | null>(`/v1/calls/${callId}/operator-score`, options)
            .then((score) => { if (!controller.signal.aborted) setOperatorScore(score); })
            .catch(() => { if (!controller.signal.aborted) setOperatorScore(null); });
        }
        setError(null);
        processing = hasAudioAnalysis && (data.processing
          || ["queued", "running", "validating"].includes(data.correction?.status ?? "")
          || versions.some((item) => ["queued", "running"].includes(item.status)));
        previousStatus = data.status;
      } catch (err) {
        if (!controller.signal.aborted && !hasCall) setError((err as Error).message);
      }
    }

    async function poll() {
      if (document.visibilityState === "visible" || !hasCall) await load();
      if (processing && !controller.signal.aborted) {
        timer = window.setTimeout(() => void poll(), 4000);
      }
    }

    void poll();
    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [callId, reload]);

  async function playAudio() {
    if (audioUrl) {
      try {
        await audioRef.current?.play();
      } catch {
        setError("پخش خودکار ممکن نشد؛ از کنترل پخش زیر استفاده کنید.");
      }
      return;
    }
    setAudioLoading(true);
    setError(null);
    try {
      await request(`/v1/calls/${callId}/audio/session`, { method: "POST" });
      setAudioUrl(`/v1/calls/${callId}/audio/content`);
    } catch {
      setError("دریافت فایل صوتی ممکن نبود؛ دوباره تلاش کنید.");
    } finally {
      setAudioLoading(false);
    }
  }

  async function reanalyze() {
    if (!call?.transcript) {
      setError("متن تماس هنوز آماده نشده است؛ پس از اتمام تبدیل صوت به متن دوباره تلاش کنید.");
      return;
    }
    setProcessingActionLoading(true);
    setError(null);
    try {
      await request<void>(`/v1/calls/${callId}/reanalyze`, { method: "POST" });
      notify("درخواست تحلیل مجدد ثبت شد (بدون هزینه اضافه).");
      setReload((value) => value + 1);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setProcessingActionLoading(false);
    }
  }

  async function retryTranscription() {
    if (!call?.can_retry_transcription) return;
    setProcessingActionLoading(true);
    setError(null);
    try {
      await request<void>(`/v1/calls/${callId}/retry-transcription`, { method: "POST" });
      notify("پردازش مجدد صوت در صف قرار گرفت.");
      setReload((value) => value + 1);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setProcessingActionLoading(false);
    }
  }

  async function retranscribe() {
    setProcessingActionLoading(true);
    setError(null);
    try {
      await request(`/v1/calls/${callId}/retranscribe`, { method: "POST" });
      notify("ساخت نسخه جدید متن بدون کسر اعتبار در صف قرار گرفت.");
      setReload((value) => value + 1);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setProcessingActionLoading(false);
    }
  }

  async function activateTranscriptVersion(revisionId: string) {
    setProcessingActionLoading(true);
    setError(null);
    try {
      await request(`/v1/calls/${callId}/transcript-versions/${revisionId}/activate`, { method: "POST" });
      const next = new URLSearchParams(searchParams);
      next.set("transcriptVersion", revisionId);
      setSearchParams(next, { replace: true });
      notify("نسخه انتخاب‌شده فعال و تحلیل مجدد در صف قرار گرفت.");
      setReload((value) => value + 1);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setProcessingActionLoading(false);
    }
  }

  async function deleteCall() {
    setDeleting(true);
    setError(null);
    try {
      await request<void>(`/v1/calls/${callId}`, { method: "DELETE" });
      notify("تماس حذف شد.");
      setDeleteConfirmationOpen(false);
      navigate("/calls", { replace: true });
    } catch (err) {
      setError((err as Error).message);
      setDeleting(false);
    }
  }

  async function correctTranscript() {
    setCorrectionLoading(true);
    setError(null);
    try {
      const result = await request<{ correction_run_id: string; status: CorrectionStatus["status"] }>(`/v1/calls/${callId}/correct-transcript`, { method: "POST" });
      if (result.status === "failed") {
        notify("تصحیح متن انجام نشد. وضعیت پردازش را بررسی کنید و دوباره تلاش کنید.", "error");
      } else if (result.status === "succeeded") {
        notify("تصحیح متن با موفقیت انجام شد.");
      } else {
        notify("درخواست تصحیح ثبت شد و در حال پردازش است.", "info");
      }
      setCall((current) => current ? {
        ...current,
        correction: {
          id: result.correction_run_id,
          status: result.status,
          trigger: "manual",
          mode: current.correction?.mode ?? "text_only",
          audio_models: current.correction?.audio_models ?? [],
          text_models: current.correction?.text_models ?? [],
          provider_model: null,
          error_code: null,
          error_detail: null,
          uncertain_items: [],
          uncertain_count: 0,
          uncertain_ratio: 0,
          queued_at: new Date().toISOString(),
          started_at: null,
          provider_submitted_at: null,
          completed_at: null,
        },
      } : current);
      setReload((value) => value + 1);
    } catch (err) {
      notify((err as Error).message, "error");
    } finally {
      setCorrectionLoading(false);
    }
  }

  async function copyTranscriptTurn(turnId: string, text: string) {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedTurnId(turnId);
      notify("متن پیام کپی شد.");
      window.setTimeout(() => setCopiedTurnId((current) => current === turnId ? null : current), 1600);
    } catch {
      notify("کپی پیام انجام نشد. متن را دستی انتخاب و کپی کنید.", "error");
    }
  }

  if (error && !call) return <ErrorBox message={error} />;
  if (!call) return <CallDetailSkeleton />;

  const insights = call.insights;
  const tasks: FollowUpTask[] = [...(Array.isArray(call.tasks) ? call.tasks : [])].sort((left, right) => {
    if (left.status === right.status) return left.created_at.localeCompare(right.created_at);
    const rank = { open: 0, in_progress: 1, done: 2 };
    return rank[left.status] - rank[right.status];
  });
  const canEditTasks = Boolean(session && CAN_EDIT_TASKS.includes(session.role));
  const correctionActive = ["queued", "running", "validating"].includes(call.correction?.status ?? "");
  const correctionButtonLabel = correctionLoading || correctionActive
    ? call.correction?.status === "validating"
      ? "در حال اعتبارسنجی…"
      : call.correction?.status === "queued"
        ? "تصحیح در صف…"
        : "در حال تصحیح…"
    : call.corrected_transcript
      ? "تصحیح دوباره متن"
      : "تصحیح متن";
  const selectedRevision = transcriptVersions.find((item) => item.id === selectedTranscriptVersion);
  const displayRevision = selectedRevision ?? transcriptVersions.find((item) => item.active);
  const visibleUtterances = selectedRevision && !selectedRevision.active
    ? transcriptView === "final" && selectedRevision.corrected_utterances.length
      ? selectedRevision.corrected_utterances
      : selectedRevision.utterances
    : transcriptView === "raw" ? call.raw_utterances : call.utterances;
  const originalTurns = buildConversationTurns(visibleUtterances);
  const { conversationTurns, speakerLabels, rightChannel } = presentTranscript(
    visibleUtterances,
    call,
    selectedRevision ? selectedRevision.speaker_mode : call.speaker_mode,
  );
  const callerDuration = originalTurns
    .filter((turn) => turn.channel === 0)
    .reduce((total, turn) => total + Math.max(0, turn.t_end_ms - turn.t_start_ms), 0);
  const agentDuration = originalTurns
    .filter((turn) => turn.channel !== 0)
    .reduce((total, turn) => total + Math.max(0, turn.t_end_ms - turn.t_start_ms), 0);
  const totalSpeechDuration = callerDuration + agentDuration;
  const speakerData = [
    { name: speakerLabels[0] ?? "گوینده ۱", value: callerDuration },
    { name: speakerLabels[1] ?? "گوینده ۲", value: agentDuration },
  ].filter((item) => item.value > 0);
  const activeSentimentProfile =
    sentimentSource === "voice"
      ? (insights?.sentiment_profile?.voice ?? insights?.sentiment_profile?.text)
      : (insights?.sentiment_profile?.text ?? insights?.sentiment_profile?.voice);
  const sentimentData = sentimentChartData(activeSentimentProfile);
  const hasAudioAnalysis = call.call_type === "answered" || call.call_type === "voicemail";
  const showProcessingDetails = hasAudioAnalysis && call.status !== "complete" && call.status !== "no_speech";
  const isAnsweredCall = call.call_type === "answered";
  const callFailed = call.status.startsWith("failed");
  const stateKind: CallStateKind = call.processing ? "processing" : callFailed ? "failed" : "empty";
  const isVoicemail = call.call_type === "voicemail";
  const isQuickDemo = isVoicemail && call.voicemail_context === "quick_demo";
  const isMissedCall = ["missed", "no_answer", "busy", "congestion", "failed", "canceled"].includes(call.call_type);

  const voiceCallButton = <VoiceCallButton className={CALL_ACTION_CLASS} number={call.direction === "outbound" ? call.dialed_number : call.caller_number} />;

  const exportTranscript = () => {
    if (!conversationTurns.length) return;
    const transcript = conversationTurns.map((turn) => {
      const speaker = speakerLabels[turn.channel] ?? `کانال ${fmt.int(turn.channel + 1)}`;
      return `${speaker} (${turn.estimated ? "تقریبی، " : ""}${fmt.duration(turn.t_start_ms)} تا ${fmt.duration(turn.t_end_ms)})\n${turn.text}`;
    }).join("\n\n--------------------\n\n");
    const heading = [
      "متن مکالمه تماس",
      `تاریخ تماس: ${fmt.dateTime(call.started_at)}`,
      `مدت تماس: ${fmt.duration(call.duration_ms)}`,
      `شماره تماس‌گیرنده: ${call.caller_number ? fmt.digits(call.caller_number) : "—"}${call.caller_name ? ` (${call.caller_name})` : ""}`,
      `شماره مقصد: ${call.dialed_number ? fmt.digits(call.dialed_number) : "—"}${call.dialed_name ? ` (${call.dialed_name})` : ""}`,
    ].join("\n");
    downloadTextFile(`call-${call.id}-transcript.txt`, `${heading}\n\n${transcript}\n`);
  };

  return (
    <div className="space-y-5">
      <ErrorBox message={error} transient />
      {isMobile && mobileHeaderActionsEl ? createPortal(
        <>
          {session && CAN_HEAR_AUDIO.includes(session.role) && call.audio_available ? (
            <ActionTooltip label={audioLoading ? "در حال آماده‌سازی صوت…" : "پخش فایل صوتی"}>
              <button type="button" className={CALL_ACTION_CLASS} onClick={() => void playAudio()} disabled={audioLoading} aria-busy={audioLoading} aria-label={audioLoading ? "در حال آماده‌سازی صوت" : "پخش فایل صوتی"}>
                {audioLoading ? <CircularAudioProgress progress={null} /> : (
                  <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="square" strokeLinejoin="miter" aria-hidden="true">
                    <path d="M5 9v6h4l5 4V5L9 9H5Z" />
                    <path d="M18 9a4 4 0 0 1 0 6M20.5 6.5a8 8 0 0 1 0 11" />
                  </svg>
                )}
              </button>
            </ActionTooltip>
          ) : null}
          {voiceCallButton}
          {(call.call_type === "answered" && (session?.role === "org_admin" || session?.role === "operator") || call.call_type === "voicemail" && session?.role === "org_admin") ? (
            <ActionTooltip label="پرسش درباره این تماس">
              <Link className={CALL_ACTION_CLASS} to={`/assistant?call_id=${call.id}`} aria-label="پرسش درباره این تماس">
                <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="square" strokeLinejoin="miter" aria-hidden="true">
                  <path d="M21 15a4 4 0 0 1-4 4H8l-5 3V7a4 4 0 0 1 4-4h10a4 4 0 0 1 4 4v8Z" />
                  <path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .8-1 1.7M12 16h.01" />
                </svg>
              </Link>
            </ActionTooltip>
          ) : null}
          <OverflowMenu label="بیشتر" actions={[
            { label: "بازگشت به تماس‌ها", onClick: () => navigate("/calls"), icon: <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="square" strokeLinejoin="miter" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg> },
            ...(session?.role === "org_admin" || session?.role === "operator" ? [{ label: call.transcript ? "تحلیل مجدد" : "پردازش مجدد صوت", onClick: () => void (call.transcript ? reanalyze() : retryTranscription()), disabled: processingActionLoading || (!call.transcript && !call.can_retry_transcription), icon: <DocumentActionIcon name="rerun" busy={processingActionLoading} /> }] : []),
            ...(isOrgAdmin(session?.role) ? [{ label: "حذف تماس", onClick: () => setDeleteConfirmationOpen(true), disabled: deleting, icon: <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="square" strokeLinejoin="miter" aria-hidden="true"><path d="M4 7h16M9 7V4h6v3M7 7l1 13h8l1-13M10 11v5M14 11v5" /></svg> }] : []),
          ]} />
        </>,
        mobileHeaderActionsEl
      ) : null}

      {call.recovery_pending ? (
        <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800" role="status">
          ارسال تحلیل با تأخیر روبه‌رو شده است؛ بازیابی خودکار فعال است و نیازی به ثبت تحلیل مجدد نیست.
        </div>
      ) : null}

      <section className="call-detail-hero card relative overflow-visible !p-0">
        <div className="absolute inset-x-0 top-0 h-1 bg-[var(--color-primary)]" />
        <div className="relative p-4 sm:p-6">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs text-[var(--color-neutral)]">
              <Link className="transition hover:text-[var(--color-primary)]" to="/calls">تماس‌ها</Link>
              <span>/</span>
              <span className="font-medium text-ink">جزئیات و تحلیل تماس</span>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge status={hasAudioAnalysis ? call.status : call.call_type} />
              <span className="text-[11px] text-[var(--color-neutral)]">شناسه {fmt.digits(call.id.slice(0, 8))}</span>
            </div>
          </div>

          <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
            <div className="flex min-w-0 flex-1 items-start gap-3">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-[var(--color-canvas)] text-[var(--color-primary)]" aria-hidden="true">
                <Icon icon={telephoneIcon} className="h-5 w-5" />
              </span>
              <div className="min-w-0 flex-1">
                <p className="text-xs text-[var(--color-neutral)]">{isQuickDemo ? "تست سریع صداسنج" : isVoicemail ? "پیام‌گیر صوتی" : isMissedCall ? "تماس ناموفق" : "مکالمه تلفنی"}</p>
                <h1 className="mt-0.5 flex flex-wrap items-center gap-2 text-lg font-semibold text-ink sm:text-xl" dir="rtl">
                  <CallParty number={call.caller_number} name={call.caller_name} />
                  <span className="text-[var(--color-accent)]" aria-hidden="true">←</span>
                  <CallParty number={call.dialed_number} name={call.dialed_name} />
                </h1>
                <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-[var(--color-neutral)]">
                  <span>{fmt.dateTime(call.started_at)}</span>
                  <span>·</span>
                  <span>{fmt.duration(call.duration_ms)}</span>
                  {call.direction ? <><span>·</span><span>{DIRECTION_LABELS[call.direction] ?? call.direction}</span></> : null}
                  {call.caller_extension ? <><span>·</span><span>داخلی مبدأ {fmt.digits(call.caller_extension)}</span></> : null}
                  {call.dialed_extension ? <><span>·</span><span>داخلی مقصد {fmt.digits(call.dialed_extension)}</span></> : null}
                  {call.agent_extension && call.direction === "inbound" && call.call_type === "answered" ? <><span>·</span><span>پاسخ‌دهنده {fmt.digits(call.agent_extension)}</span></> : null}
                  {call.pbx_evidence === "ambiguous" ? <><span>·</span><span className="text-amber-700">انتساب نیازمند بررسی</span></> : null}
                  {call.call_type === "voicemail" && call.voicemail_folder ? <><span>·</span><span>پوشهٔ صندوق {call.voicemail_folder}</span></> : null}
                  {call.call_type === "voicemail" && call.voicemail_context ? <><span>·</span><span>بافت صندوق {call.voicemail_context}</span></> : null}
                </div>
              </div>
            </div>
            {!isMobile && <div className="flex shrink-0 flex-wrap items-center justify-end gap-2">
              {voiceCallButton}
              <ActionTooltip label="بازگشت به تماس‌ها">
                <Link className={CALL_ACTION_CLASS} to="/calls" aria-label="بازگشت به تماس‌ها">
                  <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="square" strokeLinejoin="miter" aria-hidden="true">
                    <path d="m9 18 6-6-6-6" />
                  </svg>
                </Link>
              </ActionTooltip>
              {session && CAN_HEAR_AUDIO.includes(session.role) && call.audio_available ? (
                <ActionTooltip label={audioLoading ? "در حال آماده‌سازی صوت…" : "پخش فایل صوتی"}>
                  <button
                    type="button"
                    className={CALL_ACTION_CLASS}
                    onClick={() => void playAudio()}
                    disabled={audioLoading}
                    aria-busy={audioLoading}
                    aria-label={audioLoading ? "در حال آماده‌سازی صوت" : "پخش فایل صوتی"}
                  >
                    {audioLoading ? (
                      <CircularAudioProgress progress={null} />
                    ) : (
                      <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="square" strokeLinejoin="miter" aria-hidden="true">
                        <path d="M5 9v6h4l5 4V5L9 9H5Z" />
                        <path d="M18 9a4 4 0 0 1 0 6M20.5 6.5a8 8 0 0 1 0 11" />
                      </svg>
                    )}
                  </button>
                </ActionTooltip>
              ) : null}
              {(call.call_type === "answered" && (session?.role === "org_admin" || session?.role === "operator") || call.call_type === "voicemail" && session?.role === "org_admin") ? (
                <ActionTooltip label="پرسش درباره این تماس">
                  <Link className={CALL_ACTION_CLASS} to={`/assistant?call_id=${call.id}`} aria-label="پرسش درباره این تماس">
                    <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="square" strokeLinejoin="miter" aria-hidden="true">
                      <path d="M21 15a4 4 0 0 1-4 4H8l-5 3V7a4 4 0 0 1 4-4h10a4 4 0 0 1 4 4v8Z" />
                      <path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .8-1 1.7M12 16h.01" />
                    </svg>
                  </Link>
                </ActionTooltip>
              ) : null}
              {session?.role === "org_admin" || session?.role === "operator" ? (
                <ActionTooltip label={
                  processingActionLoading
                    ? "در حال ثبت درخواست…"
                    : call.transcript
                      ? "تحلیل مجدد"
                      : call.can_retry_transcription
                        ? "پردازش مجدد صوت"
                        : "پس از آماده‌شدن متن تماس، تحلیل مجدد فعال می‌شود"
                }>
                  <button
                    type="button"
                    className={CALL_ACTION_CLASS}
                    onClick={() => void (call.transcript ? reanalyze() : retryTranscription())}
                    disabled={processingActionLoading || (!call.transcript && !call.can_retry_transcription)}
                    aria-label={call.transcript ? "تحلیل مجدد" : "پردازش مجدد صوت"}
                  >
                    <DocumentActionIcon name="rerun" busy={processingActionLoading} />
                  </button>
                </ActionTooltip>
              ) : null}
              {isOrgAdmin(session?.role) ? (
                <ActionTooltip label={deleting ? "در حال حذف…" : "حذف تماس"}>
                  <button type="button" className={CALL_ACTION_CLASS} disabled={deleting} onClick={() => setDeleteConfirmationOpen(true)} aria-label="حذف تماس">
                    <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="square" strokeLinejoin="miter" aria-hidden="true">
                      <path d="M4 7h16M9 7V4h6v3M7 7l1 13h8l1-13M10 11v5M14 11v5" />
                    </svg>
                  </button>
                </ActionTooltip>
              ) : null}
            </div>}
          </div>
          {audioUrl ? (
            <div className="mt-4 border-t border-[color:var(--line)] pt-4">
              <AudioWaveformPlayer
                audioRef={audioRef}
                downloadName={`call-${call.id}-audio`}
                src={audioUrl}
                onError={() => { setAudioUrl(null); setError("پخش صوت ممکن نبود؛ اتصال را بررسی کنید و دوباره تلاش کنید."); }}
                streaming
              />
            </div>
          ) : null}
        </div>
      </section>


      {!hasAudioAnalysis ? isMissedCall ? null : <section className="card border-rose-100 bg-rose-50/50"><h2 className="font-bold text-rose-800">نوع تماس: {STATUS_LABELS[call.call_type] ?? call.call_type}</h2><p className="mt-1 text-sm text-slate-600">برای این رخداد فایل صوتی یا تحلیل مکالمه ثبت نشده است.</p></section> : showProcessingDetails ? <ProcessingCard status={call.status} progressPct={call.progress_pct} detail={call.progress_detail} /> : null}

      {isMissedCall ? (
        <section className="card border-amber-200 bg-amber-50/60">
          <h2 className="font-bold text-amber-900">جزئیات تماس ناموفق</h2>
          <p className="mt-1 text-sm leading-6 text-amber-800">
            {STATUS_LABELS[call.call_type] ?? call.call_type} — این تماس پاسخ داده نشده و فایل صوتی یا گفت‌وگویی برای تحلیل ندارد.
          </p>
          {call.error_code || call.error_detail ? <div className="mt-3 border-t border-amber-200 pt-3 text-xs leading-6 text-amber-900">{call.error_code ? <strong dir="ltr">{call.error_code}</strong> : null}{call.error_code && call.error_detail ? " — " : ""}{call.error_detail}</div> : null}
        </section>
      ) : null}

      {call.status === "no_speech" ? (
        <section className="card border-slate-200 bg-slate-50/60">
          <h2 className="font-bold text-slate-800">در این تماس گفتاری شناسایی نشد</h2>
          <p className="mt-1 text-sm leading-6 text-slate-600">
            فایل صوتی این تماس گفتار قابل تشخیصی نداشت، بنابراین تحلیلی برای آن انجام نشد؛ این تماس خطا محسوب نمی‌شود و اعتباری برای تحلیل آن کسر نشده است. اگر مطمئن‌اید مکالمه در فایل ضبط شده، «پردازش مجدد صوت» را بزنید یا فایل را با کیفیت بهتر ارسال کنید.
          </p>
          <Link className="mt-3 inline-flex text-sm font-medium text-brand-700 hover:underline" to="/help/errors/asr_no_speech">راهنمای تشخیص گفتار در تماس</Link>
        </section>
      ) : null}

      {call.status.startsWith("failed") && (call.error_code || call.error_detail) ? (
        <CallProcessingError status={call.status} code={call.error_code} detail={call.error_detail} />
      ) : null}

      {showProcessingDetails ? <ProcessingTimeline events={call.processing_events ?? []} /> : null}

      <CallMetrics call={call} conversationTurns={originalTurns} callerDuration={callerDuration} agentDuration={agentDuration} operatorScore={operatorScore} />

      <div className={call.direction !== "internal" && hasAudioAnalysis ? "grid items-stretch gap-4 xl:grid-cols-2" : "grid gap-4"}>
      {hasAudioAnalysis ? (
      <div className="card">
        <SectionTitle title="خلاصه هوشمند" description="چکیده محتوای تماس" />
        {insights?.summary ? (
          <p className="text-sm leading-7 text-slate-700">{insights.summary}</p>
        ) : (
          <EmptyState
            icon="summary" compact
            state={stateKind}
            message={call.processing ? "خلاصه در حال آماده‌سازی است…" : callFailed ? "خلاصه تولید نشد. تحلیل مجدد را اجرا کنید." : "خلاصه‌ای برای این تماس ثبت نشده است."}
            className="min-h-32"
          />
        )}
        {insights?.keywords?.length ? (
          <div className="mt-4 flex flex-wrap gap-1.5 border-t border-slate-100 pt-4">
            {insights.keywords.map((keyword) => (
              <span key={keyword} className="badge bg-brand-50 px-2.5 py-1 text-brand-700"># {keyword}</span>
            ))}
          </div>
        ) : null}
      </div>
      ) : null}

      {call.direction !== "internal" ? <section className="card overflow-visible">
        <SectionTitle
          title="کارهای قابل پیگیری"
          description="موارد عملیاتی استخراج‌شده از تماس؛ می‌توانید آن‌ها را ویرایش یا انجام‌شده کنید"
          action={
            <div className="flex w-full flex-col gap-2 sm:w-auto sm:flex-row sm:items-center">
              <Link className="btn-ghost inline-flex min-h-10 w-full items-center justify-center px-3 py-0 text-xs sm:w-auto" to="/tasks">
                همه کارها
              </Link>
              {canEditTasks ? <button type="button" className="btn inline-flex min-h-10 w-full items-center justify-center gap-1.5 px-3 py-0 text-xs sm:w-auto" onClick={() => setCreatingTask(true)}><svg className="h-4 w-4" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="square" aria-hidden="true"><path d="M10 4v12M4 10h12" /></svg>ثبت کار جدید</button> : null}
            </div>
          }
        />
        {creatingTask ? <TaskCreateDialog callId={call.id} onCancel={() => setCreatingTask(false)} onCreated={(task) => { setCreatingTask(false); setCall((current) => current ? { ...current, tasks: [...current.tasks, task] } : current); }} /> : null}
        {tasks.length === 0 ? (
          <EmptyState icon="tasks" compact message="موردی ثبت نشده است." className="min-h-36" />
        ) : (
          <ul className="space-y-2">
            {tasks.map((task) => (
              <FollowUpTaskCard
                key={task.id}
                task={task}
                canEdit={canEditTasks}
                showCallLink={false}
                onUpdated={(next) =>
                  setCall((current) =>
                    current
                      ? {
                          ...current,
                          tasks: current.tasks.map((item) => (item.id === next.id ? next : item)),
                        }
                      : current,
                  )
                }
              />
            ))}
          </ul>
        )}
      </section> : null}
      </div>

      {hasAudioAnalysis && isAnsweredCall ? <OperatorCoachSection callId={call.id} canRegenerate={canEditTasks} internal={call.direction === "internal"} /> : null}


      {isAnsweredCall && operatorScore?.criteria_scores?.length ? <section className="card"><SectionTitle title="ارزیابی عملکرد اپراتور" description={operatorScore.operator_label} /><div className="grid gap-3 md:grid-cols-2">{operatorScore.criteria_scores.map((criterion) => <div key={criterion.title} className="rounded-xl border border-slate-200 p-3"><div className="flex justify-between"><strong>{criterion.title}</strong><span>{fmt.decimal(criterion.score)}</span></div>{criterion.evidence ? <p className="mt-2 text-sm text-slate-600">{criterion.evidence}</p> : null}</div>)}</div></section> : null}

      {isAnsweredCall ? <section className="grid gap-4 xl:grid-cols-5">
        <div className="card xl:col-span-3">
          <SectionTitle
            title="روند احساس مکالمه"
            description="مقایسه تغییر امتیاز احساس مشتری و اپراتور در طول تماس"
            action={
              insights?.sentiment_profile?.voice ? (
                <div className="flex rounded-lg bg-slate-100 p-1 text-xs">
                  <button
                    className={`rounded-md px-3 py-1.5 transition ${sentimentSource === "text" ? "bg-canvas font-semibold text-brand-700 shadow-sm" : "text-slate-500"}`}
                    onClick={() => setSentimentSource("text")}
                  >
                    تحلیل متن
                  </button>
                  <button
                    className={`rounded-md px-3 py-1.5 transition ${sentimentSource === "voice" ? "bg-canvas font-semibold text-brand-700 shadow-sm" : "text-slate-500"}`}
                    onClick={() => setSentimentSource("voice")}
                  >
                    تحلیل صدا
                  </button>
                </div>
              ) : undefined
            }
          />
          {sentimentData.length ? (
            <>
              <div className="h-64" dir="ltr">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={sentimentData} margin={{ top: 8, right: 10, left: -12, bottom: 0 }}>
                    <defs>
                      <linearGradient id="callerLine" x1="0" y1="0" x2="1" y2="0">
                        <stop offset="0%" stopColor={chart.primary} />
                        <stop offset="100%" stopColor={chart.secondary} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid stroke={chart.light} strokeDasharray="4 6" vertical={false} />
                    <XAxis dataKey="stage" axisLine={false} tickLine={false} tick={{ fill: chart.neutral, fontSize: 12 }} />
                    <YAxis
                      domain={[0, 100]}
                      axisLine={false}
                      tickLine={false}
                      tick={{ fill: chart.neutral, fontSize: 11 }}
                      tickFormatter={fmt.int}
                    />
                    <Tooltip
                      formatter={(value) => fmt.percent(Number(value))}
                      contentStyle={{ borderRadius: 0, borderColor: chart.light, direction: "rtl", fontFamily: "YekanBakh" }}
                    />
                    <Legend wrapperStyle={{ direction: "rtl", fontSize: 12 }} />
                    <Line type="monotone" dataKey="مشتری" stroke="url(#callerLine)" strokeWidth={3} dot={{ r: 5, fill: chart.primary, strokeWidth: 3, stroke: "var(--color-canvas)" }} activeDot={{ r: 7 }} connectNulls />
                    <Line type="monotone" dataKey="اپراتور" stroke={chart.secondary} strokeWidth={3} dot={{ r: 5, fill: chart.secondary, strokeWidth: 3, stroke: "var(--color-canvas)" }} activeDot={{ r: 7 }} connectNulls />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-3 grid gap-2 border-t border-slate-100 pt-4 sm:grid-cols-2">
                <div className="flex items-center justify-between rounded-xl bg-brand-50/70 px-3 py-2.5">
                  <span className="text-xs font-semibold text-slate-600">احساس مشتری</span>
                  <span className="flex items-center gap-2">
                    <SentimentBadge sentiment={activeSentimentProfile?.caller.overall.label ?? null} />
                    <TrajectoryBadge trajectory={activeSentimentProfile?.caller.trajectory} />
                  </span>
                </div>
                <div className="flex items-center justify-between rounded-xl bg-violet-50/70 px-3 py-2.5">
                  <span className="text-xs font-semibold text-slate-600">احساس اپراتور</span>
                  <span className="flex items-center gap-2">
                    <SentimentBadge sentiment={activeSentimentProfile?.agent?.overall.label ?? null} />
                    <TrajectoryBadge trajectory={activeSentimentProfile?.agent?.trajectory} />
                  </span>
                </div>
              </div>
            </>
          ) : (
            <EmptyState icon="sentiment" state={stateKind} message={call.processing ? "تحلیل احساس در حال انجام است…" : callFailed ? "تحلیل احساس کامل نشد. تحلیل مجدد را اجرا کنید." : "هنوز داده کافی برای ترسیم روند احساس وجود ندارد."} className="h-64" />
          )}
        </div>

        <div className="card xl:col-span-2">
          <SectionTitle title="سهم مکالمه" description="توزیع زمان گفتار تشخیص‌داده‌شده بین دو طرف" />
          {speakerData.length ? (
            <>
              <div className="relative h-64" dir="ltr">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={speakerData} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={66} outerRadius={94} paddingAngle={4} stroke="none">
                      {speakerData.map((item, index) => (
                        <Cell key={item.name} fill={SPEAKER_COLORS[index % SPEAKER_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip
                      formatter={(value) => fmt.duration(Number(value))}
                      contentStyle={{ borderRadius: 0, borderColor: chart.light, direction: "rtl", fontFamily: "YekanBakh" }}
                    />
                  </PieChart>
                </ResponsiveContainer>
                <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center" dir="rtl">
                  <span className="text-2xl font-extrabold text-slate-800">{fmt.duration(totalSpeechDuration)}</span>
                  <span className="text-[11px] text-slate-400">گفتار مفید</span>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {speakerData.map((item, index) => (
                  <div key={item.name} className="rounded-xl border border-slate-100 bg-slate-50 p-3">
                    <div className="mb-1 flex items-center gap-2 text-xs text-slate-500">
                      <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: SPEAKER_COLORS[index % SPEAKER_COLORS.length] }} />
                      {item.name}
                    </div>
                    <div className="font-bold text-slate-700">{fmt.duration(item.value)}</div>
                    <div className="mt-0.5 text-[10px] text-slate-400">
                      {fmt.percent(totalSpeechDuration ? (item.value / totalSpeechDuration) * 100 : 0)} از گفتار
                    </div>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <EmptyState icon="conversation" state={stateKind} message={call.processing ? "سهم گفتار پس از پیاده‌سازی محاسبه می‌شود…" : call.status === "no_speech" ? "در این تماس گفتاری شناسایی نشد." : callFailed ? "داده گفتاری تولید نشد. رونویسی مجدد را اجرا کنید." : "داده گفتاری برای این تماس ثبت نشده است."} className="h-64" />
          )}
        </div>
      </section> : null}


      {hasAudioAnalysis ? <section className="grid items-stretch gap-4 lg:grid-cols-3">
        <div className="relative min-h-0 lg:col-span-2">
          <div className="card title-band flex min-h-0 flex-col lg:absolute lg:inset-0">
          <SectionTitle
            title={isVoicemail ? isQuickDemo ? "متن تست سریع" : "متن پیام صوتی" : "متن مکالمه"}
            description={isVoicemail ? `${fmt.int(conversationTurns.length)} بخش از پیام صوتی` : `${fmt.int(conversationTurns.length)} نوبت گفت‌وگو با تفکیک گوینده`}
            action={
              <div className="flex flex-wrap items-center gap-2">
                {transcriptVersions.length > 1 ? (
                  <select
                    className="input h-9 max-w-40 py-0 text-xs"
                    aria-label="نسخه خام متن"
                    value={selectedRevision?.id ?? call.active_asr_revision_id ?? ""}
                    onChange={(event) => {
                      const next = new URLSearchParams(searchParams);
                      next.set("transcriptVersion", event.target.value);
                      setSearchParams(next, { replace: true });
                    }}
                  >
                    {transcriptVersions.map((revision, index) => (
                      <option key={revision.id} value={revision.id}>
                        نسخه {fmt.int(transcriptVersions.length - index)}{revision.active ? " — فعال" : ""}
                      </option>
                    ))}
                  </select>
                ) : null}
                {selectedRevision && !selectedRevision.active && selectedRevision.status === "succeeded" ? (
                  <button type="button" className="btn h-9 px-3 py-0 text-xs" disabled={processingActionLoading} onClick={() => void activateTranscriptVersion(selectedRevision.id)}>فعال‌سازی نسخه</button>
                ) : null}
                <div className="flex h-9 border border-[color:var(--line)] bg-canvas p-0.5" role="group" aria-label="نسخه متن">
                  {(["final", "raw"] as const).map((view) => (
                    <button key={view} type="button" aria-pressed={transcriptView === view} className={`whitespace-nowrap px-3 text-xs ${transcriptView === view ? "bg-[var(--color-primary)] text-white" : "text-slate-600 hover:bg-[var(--color-canvas)]"}`} onClick={() => { const next = new URLSearchParams(searchParams); next.set("transcript", view); setSearchParams(next, { replace: true }); }}>
                      {view === "final" ? "نسخه نهایی" : "متن خام"}
                    </button>
                  ))}
                </div>
                <OverflowMenu
                  label="عملیات بیشتر متن"
                  actions={[
                    { label: "رونویسی مجدد", onClick: () => void retranscribe(), disabled: !call.audio_available || processingActionLoading || transcriptVersions.some((item) => ["queued", "running"].includes(item.status)) },
                    { label: correctionButtonLabel, onClick: () => void correctTranscript(), disabled: !call.transcript || correctionLoading || correctionActive },
                    { label: "خروجی متن مکالمه", onClick: exportTranscript, disabled: !conversationTurns.length },
                  ]}
                  details={displayRevision ? [
                    { term: "مدل", value: displayRevision.asr_model ?? "نامشخص", ltr: true },
                    ...(displayRevision.asr_identity ? [{ term: "هویت موتور", value: displayRevision.asr_identity, ltr: true }] : []),
                    ...(displayRevision.error_detail ? [{ term: "علت توقف", value: displayRevision.error_detail }] : []),
                    { term: "زمان‌بندی", value: displayRevision.timestamp_source ?? "نامشخص", ltr: true },
                    { term: "ایجاد", value: fmt.dateTime(displayRevision.created_at) },
                    { term: "تصحیح", value: displayRevision.correction_status ? ({ queued: "در صف", running: "در حال اجرا", validating: "در حال اعتبارسنجی", succeeded: "موفق", failed: "ناموفق" } as const)[displayRevision.correction_status] : "انجام نشده" },
                  ] : call.asr_model ? [{ term: "مدل", value: call.asr_model, ltr: true }] : undefined}
                />
              </div>
            }
          />
          <div id="correction-action-status" className={`text-xs ${correctionActive || (call.correction?.status === "succeeded" && call.correction.uncertain_count > 0) ? "mb-3" : ""}`} role="status" aria-live="polite">
            {correctionActive ? (
              <span className="text-[var(--color-primary)]">درخواست تصحیح فعال است؛ وضعیت به‌صورت خودکار به‌روز می‌شود.</span>
            ) : call.correction?.status === "succeeded" && call.correction.uncertain_count > 0 ? (
              <span className="text-amber-700">{fmt.int(call.correction.uncertain_count)} بخش نیازمند بررسی است ({fmt.percent(Math.round(call.correction.uncertain_ratio * 100))}).</span>
            ) : null}
          </div>
          {conversationTurns.length === 0 ? (
            <EmptyState
              icon="transcript"
              state={stateKind}
              message={call.processing ? "در حال پیاده‌سازی مکالمه…" : callFailed ? "پیاده‌سازی ناموفق بود. «رونویسی مجدد» را بزنید." : "هنوز پیاده‌سازی نشده است."}
              className="min-h-40 lg:flex-1"
            />
          ) : (
            <div className="max-h-[680px] space-y-5 overflow-y-auto rounded-xl border border-slate-100 bg-slate-50/70 p-3 sm:p-4 lg:min-h-0 lg:max-h-none lg:flex-1">
              {conversationTurns.map((utterance, index) => {
                const onRight = utterance.channel === rightChannel;
                const speaker = speakerLabels[utterance.channel] ?? `کانال ${fmt.int(utterance.channel + 1)}`;
                const turnId = `${utterance.channel}-${utterance.t_start_ms}-${index}`;
                const messageDate = new Date(Date.parse(call.started_at) + utterance.t_start_ms).toISOString();
                return (
                  <ConversationBubble
                    transcript
                    key={turnId}
                    side={onRight ? "user" : "assistant"}
                    ariaLabel={speaker}
                    actions={<>
                      <button
                        type="button"
                        className="inline-flex h-7 w-7 items-center justify-center text-[var(--color-neutral)] transition hover:bg-canvas hover:text-[var(--color-primary)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-[var(--color-primary)]"
                        onClick={() => void copyTranscriptTurn(turnId, utterance.text)}
                        aria-label={copiedTurnId === turnId ? "پیام کپی شد" : "کپی پیام"}
                        title={copiedTurnId === turnId ? "کپی شد" : "کپی پیام"}
                      >
                        <CopyIcon checked={copiedTurnId === turnId} />
                      </button>
                      <time className="px-1 text-[10px] leading-none text-[var(--color-neutral)]" dateTime={messageDate} title={fmt.dateTime(messageDate)}>
                        {fmt.dateTime(messageDate)}
                      </time>
                    </>}
                    header={
                      <div className={`mb-1.5 flex items-center justify-between gap-6 text-[11px] ${onRight ? "text-white/75" : "text-[var(--color-neutral)]"}`}>
                        <span className={`font-bold ${onRight ? "text-white" : "text-[var(--color-primary)]"}`}>{speaker}{utterance.estimated ? " — زمان تقریبی" : ""}{utterance.uncertain ? " — نیازمند بررسی" : ""}</span>
                        <span className="tabular-nums" dir="ltr">{fmt.duration(utterance.t_start_ms)} — {fmt.duration(utterance.t_end_ms)}</span>
                      </div>
                    }
                  >
                    <p className={`whitespace-pre-wrap text-sm leading-7 ${utterance.uncertain ? "underline decoration-amber-400 decoration-2 underline-offset-4" : ""}`} dir="auto">{utterance.text}</p>
                  </ConversationBubble>
                );
              })}
            </div>
          )}
          {call.correction ? (
            <div className={`mt-4 border p-3 text-xs ${call.correction.status === "failed" ? "border-rose-200 bg-rose-50 text-rose-800" : "border-emerald-100 bg-emerald-50/50 text-emerald-800"}`} role="status">
              وضعیت تصحیح: {({ queued: "در صف", running: "در حال اجرا", validating: "در حال اعتبارسنجی", succeeded: "موفق", failed: "ناموفق" } as const)[call.correction.status]}
              {call.correction.provider_model ? ` — مدل: ${call.correction.provider_model}` : ""}
              {call.correction.error_detail ? ` — ${call.correction.error_detail}` : ""}
            </div>
          ) : null}
          </div>
        </div>

        <aside className="space-y-4">


          {insights?.topics?.length ? (
            <div className="card">
              <SectionTitle title="موضوعات مکالمه" />
              <div className="flex flex-wrap gap-2">
                {insights.topics.map((topic) => (
                  <span key={topic} className="rounded-lg border border-violet-100 bg-violet-50 px-3 py-1.5 text-xs text-violet-700">{topic}</span>
                ))}
              </div>
            </div>
          ) : null}

          {call.sales ? (
            <div className="card">
              <SectionTitle title="نتیجه فروش" description="تخمین AI؛ نتیجه رسمی پس از اتصال CRM مشخص می‌شود" />
              <dl className="grid grid-cols-2 gap-3 text-sm">
                <div className="rounded-xl bg-slate-50 p-3"><dt className="text-xs text-slate-400">مرحله قیف</dt><dd className="mt-1 font-semibold">{call.sales.funnel_stage}</dd></div>
                <div className="rounded-xl bg-slate-50 p-3"><dt className="text-xs text-slate-400">نتیجه</dt><dd className="mt-1"><OutcomeBadge outcome={call.sales.outcome} /></dd></div>
                <div className="rounded-xl bg-slate-50 p-3"><dt className="text-xs text-slate-400">قطعیت</dt><dd className="mt-1 font-semibold">{call.sales.certainty}</dd></div>
                <div className="rounded-xl bg-slate-50 p-3"><dt className="text-xs text-slate-400">اطمینان</dt><dd className="mt-1 font-semibold">{fmt.decimal(call.sales.confidence * 100)}٪</dd></div>
              </dl>
              {call.sales.product ? <p className="mt-3 text-sm"><span className="text-slate-400">محصول: </span>{call.sales.product}</p> : null}
              {call.sales.objections.length ? <div className="mt-3 flex flex-wrap gap-2">{call.sales.objections.map((item) => <span key={item} className="badge bg-amber-50 text-amber-700">{item}</span>)}</div> : null}
              {call.sales.win_loss_reason ? <p className="mt-3 text-sm"><span className="text-slate-400">دلیل: </span>{call.sales.win_loss_reason}</p> : null}
              {call.sales.next_action ? <p className="mt-3 rounded-xl bg-brand-50 p-3 text-sm text-brand-800">اقدام بعدی: {call.sales.next_action}</p> : null}
              {call.sales.evidence.length ? <div className="mt-4 border-t pt-3"><p className="mb-2 text-xs font-bold text-slate-500">شواهد</p>{call.sales.evidence.map((item, index) => <blockquote key={index} className="mb-2 border-r-2 border-brand-300 pr-3 text-xs leading-6 text-slate-600">{item.text}</blockquote>)}</div> : null}
            </div>
          ) : null}

          <div className="card">
            <SectionTitle title="موجودیت‌های استخراج‌شده" />
            {insights?.ner && Object.values(insights.ner).some((values) => values?.length) ? (
              <dl className="space-y-3 text-sm">
                {Object.entries(insights.ner).map(([key, values]) => (
                  <div key={key} className="rounded-xl bg-slate-50 p-3">
                    <dt className="mb-1.5 text-[11px] font-semibold text-slate-400">{NER_LABELS[key] ?? key}</dt>
                    <dd className="text-slate-700" dir="auto">{values?.length ? values.join("، ") : "—"}</dd>
                  </div>
                ))}
              </dl>
            ) : (
              <EmptyState icon="entities" compact state={stateKind} message={call.processing ? "در حال استخراج اطلاعات…" : callFailed ? "استخراج اطلاعات کامل نشد." : "موردی استخراج نشده است."} className="min-h-32" />
            )}
          </div>

          {call.prompt_version || call.llm_model || insights?.sentiment_profile?.voice_model ? (
            <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 px-4 py-3 text-[11px] leading-6 text-slate-400">
              {call.prompt_version ? <div>نسخه پرامپت: {call.prompt_version}</div> : null}
              {call.llm_model ? <div>مدل تحلیل: {call.llm_model}</div> : null}
              {insights?.sentiment_profile?.voice_model ? (
                <div className="break-all">
                  مدل تحلیل صدا:{" "}
                  <span dir="ltr">{insights.sentiment_profile.voice_model}</span>
                </div>
              ) : null}
              {call.analysis_run_id ? (
                <div>شناسه اجرا: {fmt.digits(call.analysis_run_id.slice(0, 12))}</div>
              ) : null}
              {call.memory_sha256 ? <div>نسخه مموری: {call.memory_sha256.slice(0, 12)} · {fmt.int(call.memory_versions.length)} مورد</div> : null}
            </div>
          ) : null}
        </aside>
      </section> : null}
      <ConfirmDialog
        open={deleteConfirmationOpen}
        title="حذف تماس"
        description="این تماس، فایل صوتی، متن، تحلیل‌ها و کارهای مرتبط برای همیشه حذف می‌شوند. این عملیات قابل بازگشت نیست."
        confirmLabel="حذف تماس"
        destructive
        busy={deleting}
        onCancel={() => setDeleteConfirmationOpen(false)}
        onConfirm={() => void deleteCall()}
      />
    </div>
  );
}
