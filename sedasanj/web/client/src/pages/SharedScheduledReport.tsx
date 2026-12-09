import { useEffect } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { useResource } from "@cbi/web-shared/lib/useResource";
import { fmt, request } from "../api";
import { useAuth } from "../auth";
import { BrandLogo } from "../components/BrandLogo";
import { ReportDocumentActions, ReportHeader, ReportSections, RunStatusBadge, reportPeriod } from "../components/ScheduledReportDocument";
import { ErrorBox, Loading } from "../components/Widgets";
import { reportTabFromSearch, type ReportTab } from "../lib/scheduledReportNavigation.mjs";
import type { SharedReport } from "../lib/scheduledReports";
import "./shared-scheduled-report.css";

export default function SharedScheduledReport() {
  const { hash } = useLocation();
  const shareToken = /^#([A-Za-z0-9_-]{24})\.([A-Za-z0-9_-]{20})\.([A-Za-z0-9_-]{20})$/.exec(hash)?.slice(1).join("") ?? "";
  return <SharedReportDocument key={hash} shareToken={shareToken} />;
}

function SharedReportDocument({ shareToken }: { shareToken: string }) {
  const { session, loading } = useAuth();
  const { pathname, hash } = useLocation();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const report = useResource<SharedReport>((signal) => request("/v1/scheduled-reports/shared", {
    headers: { "X-Report-Share": shareToken },
    retry: false,
    signal,
  }), [shareToken]);
  const detail = report.data;

  useEffect(() => {
    if (!detail) return;
    const previousTitle = document.title;
    document.title = `${detail.title || detail.name} | صداسنج`;
    return () => { document.title = previousTitle; };
  }, [detail]);

  function selectTab(tab: ReportTab) {
    const next = new URLSearchParams(params);
    next.set("detail_tab", tab);
    // setSearchParams navigates to a search-only URL and drops the share fragment.
    navigate({ pathname, search: next.toString(), hash }, { replace: true });
  }

  const period = detail && reportPeriod(detail);
  return <main className="shared-report mx-auto flex max-w-6xl flex-col gap-4 px-3 py-4 text-ink sm:px-6 sm:py-6" dir="rtl" lang="fa">
    <header className="flex items-center justify-between gap-3">
      <a href="/" className="inline-flex min-h-11 items-center" aria-label="صداسنج"><BrandLogo className="w-28" /></a>
      {!loading ? (session ? <a href="/" className="btn h-9 whitespace-nowrap px-3 py-0 text-xs">داشبورد</a> : <a href="/login" className="btn h-9 whitespace-nowrap px-3 py-0 text-xs">ورود</a>) : null}
    </header>
    <ErrorBox message={report.error} />
    {detail && period ? <>
      <ReportHeader report={detail} period={period}
        status={<RunStatusBadge run={{ status: "succeeded", next_attempt_at: null }} />}
        actions={detail.content ? <ReportDocumentActions run={detail} content={detail.content} period={period} standalone /> : null}
      />
      <ReportSections report={detail} tab={reportTabFromSearch(params)} onTabChange={selectTab} timezone={period.timezone} standalone
        sources={detail.source_count ? <p className="text-sm">تماس‌های منبع: {fmt.int(detail.source_count)}</p> : undefined}
      />
    </> : !report.error ? <Loading /> : null}
  </main>;
}
