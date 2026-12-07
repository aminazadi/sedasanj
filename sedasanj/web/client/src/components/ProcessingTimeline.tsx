import { fmt } from "../api";
import type { MeetingProcessingEvent, ProcessingEvent } from "../types";
import { orderProcessingEvents, processingEventState } from "./timelineUtils.mjs";

const EVENT_KIND_LABELS: Record<string, string> = {
  pipeline: "آماده‌سازی",
  asr: "تبدیل گفتار",
  emotion: "تحلیل لحن صدا",
  correction: "تصحیح هوشمند متن",
  llm: "تحلیل هوشمند",
  notify: "اطلاع‌رسانی",
  speakers: "تفکیک گویندگان",
  minutes: "صورت‌جلسه",
  document: "تهیه سند",
};

const STATE_STYLES: Record<string, string> = {
  error: "border-[var(--color-danger)] text-[var(--color-danger)]",
  warning: "border-[var(--color-warning)] text-[var(--color-warning)]",
  success: "border-[var(--color-success)] text-[var(--color-success)]",
  pending: "border-[color:var(--line)] text-[var(--color-neutral)]",
  active: "border-[var(--color-primary)] text-[var(--color-primary)]",
};

export default function ProcessingTimeline({ events }: { events: (ProcessingEvent | MeetingProcessingEvent)[] }) {
  if (!events.length) return null;

  const orderedEvents = orderProcessingEvents(events);
  return (
    <details className="card group !p-0" dir="rtl">
      <summary className="flex cursor-pointer list-none items-center justify-between gap-4 px-5 py-4 [&::-webkit-details-marker]:hidden">
        <span className="text-sm font-bold text-ink">گزارش اجرای پردازش</span>
        <span className="flex h-9 w-9 shrink-0 items-center justify-center border border-[color:var(--line)] bg-canvas text-ink transition-transform duration-200 group-open:rotate-180" aria-hidden="true">
          <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="square" strokeLinejoin="miter"><path d="m6 9 6 6 6-6" /></svg>
        </span>
      </summary>
      <div className="max-h-[32rem] overflow-y-auto overscroll-contain border-t border-[color:var(--line)] px-5 py-5 sm:max-h-[42rem] sm:px-6">
        <ol>
          {orderedEvents.map((event, index) => {
            const state = processingEventState(event);
            const message = "message" in event ? event.message : event.detail;
            const errorCode = "error_code" in event ? event.error_code : null;
            const errorDetail = "error_detail" in event ? event.error_detail : null;
            return (
              <li key={event.id} className="relative flex gap-4 pb-5 last:pb-0">
                {index < orderedEvents.length - 1 ? <span className="absolute right-[15px] top-8 h-[calc(100%-2rem)] w-px bg-[color:var(--line)]" aria-hidden="true" /> : null}
                <span className={`relative z-10 flex h-8 w-8 shrink-0 items-center justify-center border bg-canvas text-xs font-semibold ${STATE_STYLES[state.tone]}`} aria-hidden="true">{fmt.int(index + 1)}</span>
                <div className="min-w-0 flex-1 border border-[color:var(--line)] bg-canvas px-4 py-3">
                  <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-semibold text-ink">{EVENT_KIND_LABELS[event.kind] ?? "پردازش"}</span>
                      <span className={`border px-2 py-0.5 text-[11px] ${STATE_STYLES[state.tone]}`}>{state.label}</span>
                    </div>
                    <time className="text-[11px] text-[var(--color-neutral)]" dateTime={event.created_at} dir="rtl">{fmt.dateTime(event.created_at)}</time>
                  </div>
                  {message ? <p className="mt-2 whitespace-pre-wrap break-words text-xs leading-6 text-ink">{message}</p> : null}
                  {errorCode || errorDetail ? (
                    <details className="mt-3 border-t border-[color:var(--line)] pt-2 text-xs text-[var(--color-danger)]">
                      <summary className="w-fit cursor-pointer font-medium">{errorCode ? <>کد خطا: <bdi>{errorCode}</bdi></> : "جزئیات خطا"}</summary>
                      {errorDetail ? <div className="mt-2 whitespace-pre-wrap break-words leading-6" dir="auto">{errorDetail}</div> : null}
                    </details>
                  ) : null}
                </div>
              </li>
            );
          })}
        </ol>
      </div>
    </details>
  );
}
