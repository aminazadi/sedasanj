import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import JalaliDatePicker from "@cbi/web-shared/components/JalaliDatePicker";
import { fmt } from "../api";
import FormDialog from "./FormDialog";

const PRESETS = [{ value: "7", label: "۷ روز" }, { value: "30", label: "۳۰ روز" }, { value: "90", label: "۹۰ روز" }];

type Range = { from: string; to: string };

export function DateRangePicker({ range, from, to, onChange, compact = false }: Range & {
  range: string;
  onChange: (value: { range: string; from?: string; to?: string }) => void;
  compact?: boolean;
}) {
  const [draft, setDraft] = useState<Range | null>(null);
  const [isMobile, setIsMobile] = useState(() => typeof window !== "undefined" && window.matchMedia("(max-width: 767px)").matches);
  useEffect(() => {
    if (typeof window === "undefined") return;
    const media = window.matchMedia("(max-width: 767px)");
    const handler = (event: MediaQueryListEvent) => setIsMobile(event.matches);
    media.addEventListener("change", handler);
    return () => media.removeEventListener("change", handler);
  }, []);
  const complete = draft?.from && draft.to && draft.from <= draft.to;

  function buttonClass(value: string) {
    return `rounded-lg border px-3 py-2 text-sm transition ${range === value ? "border-brand-200 bg-canvas font-bold text-brand-700" : "border-transparent text-slate-600 hover:border-slate-200 hover:bg-canvas"}`;
  }

  function handleSelect(value: string) {
    if (value === "custom") setDraft({ from, to });
    else onChange({ range: value });
  }

  const containerClass = `flex flex-wrap items-center gap-2 ${compact ? "justify-end" : "p-5"}`;

  return (
    <div className={containerClass}>
      {isMobile ? (
        <select
          className="input !w-auto min-h-[42px] py-2 text-sm"
          value={PRESETS.some((preset) => preset.value === range) ? range : "custom"}
          aria-label="بازهٔ زمانی"
          onChange={(event) => handleSelect(event.target.value)}
        >
          {PRESETS.map(({ value, label }) => (
            <option key={value} value={value}>{label}</option>
          ))}
          <option value="custom">بازهٔ دلخواه</option>
        </select>
      ) : (
        <div className="flex rounded-xl border border-slate-200 bg-slate-50 p-1">
          {PRESETS.map(({ value, label }) => (
            <button key={value} type="button" className={buttonClass(value)} aria-pressed={range === value} onClick={() => onChange({ range: value })}>
              {label}
            </button>
          ))}
          <button type="button" className={buttonClass("custom")} aria-haspopup="dialog" aria-pressed={range === "custom"} onClick={() => setDraft({ from, to })}>
            بازه دلخواه
          </button>
        </div>
      )}
      {/* Keep the calendar form outside the export form and stop React submit bubbling. */}
      {createPortal(<div onSubmit={(event) => event.stopPropagation()}>
      <FormDialog
        open={draft !== null}
        title="انتخاب بازه زمانی"
        description="ابتدا روز شروع و سپس روز پایان را انتخاب کنید."
        submitLabel="اعمال بازه"
        submitDisabled={!complete}
        onClose={() => setDraft(null)}
        onSubmit={() => {
          if (!draft || !complete) return;
          onChange({ range: "custom", ...draft });
          setDraft(null);
        }}
      >
        {draft && <>
          <div className="date-range-summary flex justify-between gap-2 text-sm" aria-live="polite">
            <span>شروع: {draft.from ? fmt.calendarDate(draft.from) : "—"}</span>
            <span>پایان: {draft.to ? fmt.calendarDate(draft.to) : "—"}</span>
          </div>
          <JalaliDatePicker
            value={draft.from}
            inlineRangeEnd={draft.to}
            onChange={(day) => setDraft(!draft.from || draft.to || day < draft.from
              ? { from: day, to: "" }
              : { from: draft.from, to: day })}
          />
        </>}
      </FormDialog>
      </div>, document.body)}
    </div>
  );
}