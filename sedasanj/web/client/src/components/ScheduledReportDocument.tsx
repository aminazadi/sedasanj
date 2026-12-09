import type { ReactNode } from "react";
import { fmt } from "../api";
import { useChartColors } from "@cbi/web-shared/lib/theme";
import { AssistantCharts } from "./AssistantCharts";
import DocumentActions from "./DocumentActions";
import DocumentHeader from "./DocumentHeader";
import DocumentTabs from "./DocumentTabs";
import { Empty } from "./Widgets";
import { REPORT_TABS, type ReportTab } from "../lib/scheduledReportNavigation.mjs";
import MarkdownMessage from "./MarkdownMessage";
import type { SharedReport } from "../lib/scheduledReports";

type ReportDocument = Omit<SharedReport, "source_count">;

export const statuses: Record<string, string> = { queued: "در صف", running: "در حال ساخت", succeeded: "آماده", failed: "ناموفق" };
function runStatusLabel(run: { status: string; next_attempt_at: string | null }) {
  return run.status === "queued" && run.next_attempt_at ? "در انتظار تلاش مجدد" : statuses[run.status] ?? run.status;
}

/** Square tag with a status dot, in the chart palette. */
export function RunStatusBadge({ run }: { run: { status: string; next_attempt_at: string | null } }) {
  const chart = useChartColors();
  const statusColors: Record<string, string> = { queued: chart.warning, running: chart.cyan, succeeded: chart.primary, failed: chart.danger };
  const color = statusColors[run.status] ?? chart.neutral;
  return <span className="badge border bg-[var(--color-canvas)] font-semibold" style={{ borderColor: color, color }}><span className="inline-block h-2 w-2 rounded-full" style={{ background: color }} aria-hidden="true" />{runStatusLabel(run)}</span>;
}

export function TriggerBadge({ trigger }: { trigger: string }) {
  return <span className="badge border border-[var(--color-accent)] bg-[var(--color-canvas)] text-slate-600">{trigger === "manual" ? "اجرای دستی" : "زمان‌بندی‌شده"}</span>;
}

export function reportPeriod(run: Pick<SharedReport, "timezone" | "from_date" | "to_date">) {
  const format = (timeZone: string) => new Intl.DateTimeFormat("fa-IR-u-ca-persian", {
    dateStyle: "short", timeStyle: "short", timeZone,
  });
  let timezone = run.timezone;
  let formatter: Intl.DateTimeFormat;
  try {
    formatter = format(timezone);
  } catch {
    timezone = "Asia/Tehran";
    formatter = format(timezone);
  }
  return { timezone, window: `${formatter.format(new Date(run.from_date))} تا ${formatter.format(new Date(run.to_date))}` };
}

export function ReportCoverage({ coverage }: { coverage: Record<string, unknown> }) {
  return <>
    <div className="mb-4 grid gap-3 sm:grid-cols-3">{([["تماس‌ها", coverage.calls], ["تماس‌های ایندکس‌شده", coverage.indexed_calls], ["شواهد معنایی", coverage.semantic_results]] as Array<[string, unknown]>).map(([label, value]) => <div key={String(label)} className="border border-[var(--color-accent)] bg-[var(--color-canvas)] p-3"><div className="text-xs text-slate-500">{label}</div><div className="mt-1 text-xl font-bold text-[var(--color-primary)]">{fmt.int(Number(value || 0))}</div></div>)}</div>
        {Array.isArray(coverage.warnings) && coverage.warnings.length ? <ul className="mb-4 list-inside list-disc text-sm text-slate-600">{coverage.warnings.map((warning, index) => <li key={index}>{String(warning)}</li>)}</ul> : null}
  </>;
}

export function ReportDocumentActions({ run, content, period, standalone }: { run: ReportDocument; content: string; period: ReturnType<typeof reportPeriod>; standalone?: boolean }) {
  const metadata: Array<[string, string]> = [["بازه گزارش", period.window]];
  if (run.title && run.title !== run.name) metadata.push(["نام زمان‌بندی", run.name]);
  metadata.push(["منطقه زمانی", period.timezone]);
  return (
    <DocumentActions iconOnly contentKey={content + JSON.stringify([run.charts, run.coverage, metadata])} title={run.title || run.name} kind="گزارش زمان‌بندی‌شده" metadata={metadata}>
      <MarkdownMessage content={content} standalone={standalone} linkCallIds />
      <AssistantCharts charts={run.charts ?? []} print />
    </DocumentActions>
  );
}

const TAB_LABELS: Record<ReportTab, string> = {
  report: "گزارش",
  sources: "منابع و پوشش",
  criteria: "معیارهای گزارش",
};

export function ReportHeader({ report, status, actions, period }: {
  report: ReportDocument;
  status?: ReactNode;
  actions: ReactNode;
  period: ReturnType<typeof reportPeriod>;
}) {
  return <DocumentHeader title={report.title || report.name} status={status} actions={actions}
    metadata={<><span>{period.window}</span>{report.title && report.title !== report.name ? <span>نام زمان‌بندی: {report.name}</span> : null}</>}
  />;
}

export function ReportSections({ report, tab, onTabChange, timezone, sources, editor, active, standalone }: {
  report: ReportDocument;
  tab: ReportTab;
  onTabChange: (tab: ReportTab) => void;
  timezone: string;
  sources: ReactNode;
  editor?: ReactNode;
  active?: boolean;
  standalone?: boolean;
}) {
  return <section className="card">
    <DocumentTabs align="start" value={tab} options={REPORT_TABS.map(value => ({ value, label: TAB_LABELS[value] }))} onChange={onTabChange} label="بخش‌های گزارش" />
    <div hidden={tab !== "report"} role="tabpanel" aria-label={TAB_LABELS.report}>
      {report.content ? <div className="document-body">{editor ?? <MarkdownMessage content={report.content} standalone={standalone} linkCallIds />}</div>
        : <Empty>{active ? "متن گزارش پس از پایان پردازش اینجا نمایش داده می‌شود." : "متنی برای این گزارش ثبت نشده است."}</Empty>}
      <AssistantCharts charts={report.charts ?? []} print />
    </div>
    {tab === "sources" ? <div role="tabpanel" aria-label={TAB_LABELS.sources}>
      <ReportCoverage coverage={report.coverage} />
      {sources ?? <Empty>تماسی به‌عنوان منبع این گزارش ثبت نشده است.</Empty>}
    </div> : null}
    {tab === "criteria" ? <div role="tabpanel" aria-label={TAB_LABELS.criteria}>
      <p className="whitespace-pre-wrap text-sm leading-8">{report.instructions}</p>
      <p className="mt-4 text-xs text-slate-500">منطقه زمانی: <bdi>{timezone}</bdi></p>
    </div> : null}
  </section>;
}
