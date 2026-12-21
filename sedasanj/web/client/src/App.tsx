import { canVisitPanel, hasPanelAccess, panelHome } from "./lib/panelAccess";
import { Link } from "react-router-dom";
import { useLayoutEffect, useRef, useState } from "react";
import AssistantMark from "./components/AssistantMark";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import Layout from "./components/Layout";
import { isOperator, isOrgAdmin, useAuth } from "./auth";
import Account from "./pages/Account";
import Transactions from "./pages/Transactions";
import AccountSettings from "./pages/AccountSettings";
import OrganizationDataHistory from "./pages/OrganizationDataHistory";
import { ORGANIZATION_DATA_HISTORY_PATH } from "./pages/organizationDataShared";
import About from "./pages/About";
import { HelpArticlePage, HelpErrorPage, HelpHome } from "./pages/Help";
import CallDetailPage from "./pages/CallDetail";
import Calls from "./pages/Calls";
import Contacts from "./pages/Contacts";
import Extensions from "./pages/Extensions";
import MeetingDetailPage from "./pages/MeetingDetail";
import Meetings from "./pages/Meetings";
import ExportCenterPage from "./pages/exports/ExportCenterPage";
import Contact from "./pages/Contact";
import ChoosePlan from "./pages/ChoosePlan";
import Checkout from "./pages/Checkout";
import ChangePlan from "./pages/ChangePlan";
import Landing from "./pages/Landing";
import Login from "./pages/Login";
import Legal from "./pages/Legal";
import JalaseNegarInstall from "./pages/JalaseNegarInstall";
import Overview from "./pages/Overview";
import Tasks from "./pages/Tasks";
import Assistant from "./pages/Assistant";
import ScheduledReports from "./pages/ScheduledReports";
import ScheduledReportDetail from "./pages/ScheduledReportDetail";
import OperatorScores from "./pages/OperatorScores";
import PaymentResult from "./pages/PaymentResult";
import Solutions from "./pages/Solutions";
import JalaseNegar from "./pages/JalaseNegar";
import Signup from "./pages/Signup";
import Profile from "./pages/Profile";
import QuickDemo from "./pages/QuickDemo";
import MemberAccountAction from "./pages/MemberAccountAction";
import DemoRecorder from "./pages/DemoRecorder";
import { RouteLoadingOverlay } from "./components/BrandLoader";
import PublicAssistantWidget from "./components/PublicAssistantWidget";
import Setup from "./pages/Setup";

/** Old one-page-per-section links keep working: they open the matching tab. */
function SetupRedirect({ tab }: { tab: string }) {
  const { search } = useLocation();
  const product = new URLSearchParams(search).get("product");
  const next = new URLSearchParams({ tab });
  if (product) next.set("product", product);
  return <Navigate to={`/setup?${next}`} replace />;
}

export default function App() {
  const { session, loading } = useAuth();
  const location = useLocation();
  const [initialLoaderComplete, setInitialLoaderComplete] = useState(false);

  const showLoader = loading || !initialLoaderComplete;
  const assistantStart = useRef<DOMRect | null>(null);
  const loaderMark = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    if (showLoader) {
      assistantStart.current = loaderMark.current?.getBoundingClientRect() ?? null;
      return;
    }
    const start = assistantStart.current;
    assistantStart.current = null;
    if (!start || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const trigger = document.querySelector(".quick-assistant-trigger");
    if (!trigger) return;
    const end = trigger.getBoundingClientRect();
    trigger.animate([
      { translate: `${start.left - end.left}px ${start.bottom - end.bottom}px`, scale: `${start.width / end.width}` },
      { translate: "0 0", scale: "1" },
    ], { duration: 720, easing: "cubic-bezier(.45, 0, .2, 1)" });
  }, [showLoader, session, location.pathname]);

  if (location.pathname === "/demo/record") return <DemoRecorder key={location.search + location.hash} />;
  if (showLoader) {
    const showAssistant = !["/account-action", "/quick-demo"].includes(location.pathname) && (
      !session || (location.pathname !== "/assistant" && (session.role === "org_admin" || session.role === "operator") &&
        hasPanelAccess(session, "assistant") && new URLSearchParams(location.search).get("assistant_widget") !== "open")
    );
    return <>
      <RouteLoadingOverlay persist={loading} onComplete={() => setInitialLoaderComplete(true)} />
      {showAssistant && <div ref={loaderMark} aria-hidden="true" className="pointer-events-none fixed left-1/2 bottom-[calc(50%+min(5rem,18vw,22dvh))] z-[101] -translate-x-1/2 motion-reduce:hidden">
        <AssistantMark className="size-[min(7rem,26dvh)] drop-shadow-[0_10px_20px_rgba(34,55,32,0.35)]" />
      </div>}
    </>;
  }
  if (location.pathname === "/account-action") return <MemberAccountAction />;
  if (location.pathname === "/quick-demo") return <QuickDemo />;
  if (!session) {
    return (
      <>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/help" element={<HelpHome framed />} />
          <Route path="/help/errors/:code" element={<HelpErrorPage framed />} />
          <Route path="/help/:slug" element={<HelpArticlePage framed />} />
          <Route path="/about" element={<About />} />
          <Route path="/solutions" element={<Solutions />} />
          <Route path="/jalase-negar" element={<JalaseNegar />} />
          <Route path="/contact" element={<Contact />} />
          <Route path="/terms" element={<Legal slug="terms" />} />
          <Route path="/privacy" element={<Legal slug="privacy" />} />
          <Route path="/cancellation" element={<Legal slug="cancellation" />} />
          <Route path="/signup" element={<Signup />} />
          <Route path="/login" element={<Login />} />
          <Route path="/quick-demo" element={<QuickDemo />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        <PublicAssistantWidget />
      </>
    );
  }

  if (location.pathname === "/" && ["#features", "#pricing"].includes(location.hash)) return <Landing />;
  if (!canVisitPanel(session, location.pathname, location.search)) {
    if (location.pathname === "/") return <Navigate to={panelHome(session)} replace />;
    return <Layout><div className="card space-y-3" role="alert"><h1 className="text-xl font-bold">دسترسی این بخش فعال نیست</h1><p>از مدیر سازمان بخواهید دسترسی این بخش را برای حساب شما بررسی کند.</p><Link className="btn-ghost" to="/profile">رفتن به پروفایل</Link></div></Layout>;
  }

  const operator = isOperator(session.role);
  const orgAdmin = isOrgAdmin(session.role);
  const exportHome = ["/exports/reports", "/exports/meetings", "/exports/calls"]
    .find((path) => canVisitPanel(session, path)) ?? panelHome(session);

  return (
    <Layout>
        <Routes>
        <Route path="/" element={<Overview />} />
        <Route path="/calls" element={<Calls />} />
        <Route path="/voicemails" element={<Calls voicemailOnly />} />
        <Route path="/quick-demo" element={<QuickDemo />} />
        <Route path="/calls/:callId" element={<CallDetailPage />} />
        <Route path="/meetings" element={<Meetings />} />
        <Route path="/meetings/:meetingId" element={<MeetingDetailPage />} />
        <Route path="/exports" element={<Navigate to={exportHome} replace />} />
        <Route path="/exports/reports" element={<ExportCenterPage kind="reports" />} />
        <Route path="/exports/meetings" element={<ExportCenterPage kind="meetings" />} />
        <Route path="/exports/calls" element={<ExportCenterPage kind="calls" />} />
        <Route path="/jalase-negar-install" element={<JalaseNegarInstall />} />
        <Route path="/contacts" element={<Contacts />} />
        <Route path="/extensions" element={<Extensions />} />
        <Route path="/tasks" element={<Tasks />} />
        <Route path="/assistant" element={<Assistant />} />
        {orgAdmin ? <Route path="/scheduled-reports/runs/:runId" element={<ScheduledReportDetail />} /> : null}
        {orgAdmin ? <Route path="/scheduled-reports" element={<ScheduledReports />} /> : null}
        <Route path="/messenger-bots" element={<Navigate to="/account-settings?tab=messenger" replace />} />
        <Route path="/operator-scores" element={<OperatorScores />} />
        <Route path="/profile" element={<Profile />} />
        {operator ? null : <Route path="/account" element={<Account />} />}
        {operator ? null : <Route path="/account/transactions" element={<Transactions />} />}
        {orgAdmin ? <Route path="/checkout" element={<Checkout />} /> : null}
        {orgAdmin ? <Route path="/plans" element={<ChoosePlan />} /> : null}
        {orgAdmin ? <Route path="/billing/change-plan" element={<ChangePlan />} /> : null}
        <Route path="/account-settings" element={<AccountSettings />} />
        {orgAdmin ? <Route path={ORGANIZATION_DATA_HISTORY_PATH} element={<OrganizationDataHistory />} /> : null}
        {orgAdmin ? <Route path="/kpi-settings" element={<Navigate to="/account-settings?tab=kpi" replace />} /> : null}
        {orgAdmin ? <Route path="/payment-result" element={<PaymentResult />} /> : null}
        {operator ? null : <Route path="/install" element={<SetupRedirect tab="setup" />} />}
        {operator ? null : <Route path="/module-changelog" element={<SetupRedirect tab="releases" />} />}
        {orgAdmin ? <Route path="/freepbx-servers" element={<SetupRedirect tab="servers" />} /> : null}
        <Route path="/setup" element={<Setup />} />
        <Route path="/jalase-menu" element={<Navigate to="/account-settings?tab=jalase" replace />} />
        <Route path="/help" element={<HelpHome framed={false} />} />
        <Route path="/help/errors/:code" element={<HelpErrorPage framed={false} />} />
        <Route path="/help/:slug" element={<HelpArticlePage framed={false} />} />
        <Route path="/about" element={<About />} />
        <Route path="/solutions" element={<Solutions />} />
        <Route path="/jalase-negar" element={<JalaseNegar />} />
        <Route path="/contact" element={<Contact />} />
        <Route path="/terms" element={<Legal slug="terms" />} />
        <Route path="/privacy" element={<Legal slug="privacy" />} />
        <Route path="/cancellation" element={<Legal slug="cancellation" />} />
        <Route path="/api-docs" element={<SetupRedirect tab="docs" />} />
        <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Layout>
  );
}
