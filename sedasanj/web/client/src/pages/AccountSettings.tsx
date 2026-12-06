import { useEffect, useRef } from "react";
import { hasPanelAccess, SETTINGS_ACCESS } from "../lib/panelAccess";
import { Link, Navigate, useSearchParams } from "react-router-dom";
import { isOrgAdmin, useAuth } from "../auth";
import AiInstructionsPanel from "../components/AiInstructionsPanel";
import JalaseNegarMenuSettings from "../components/JalaseNegarMenuSettings";
import JalaseNegarPairing from "../components/JalaseNegarPairing";
import MessengerBotsSettings from "../components/MessengerBotsSettings";
import ScoreRubricSettings from "../components/ScoreRubricSettings";
import Account from "./Account";
import OrganizationData from "./OrganizationData";
import KpiSettings from "./KpiSettings";
import { PageHeader } from "../components/PageHeader";

const TABS = [
  { id: "scoring", label: "امتیاز عملکرد", description: "معیارهای ارزیابی تماس" },
  { id: "ai", label: "دستورهای هوش مصنوعی", description: "صورت‌جلسه و مربی" },
  { id: "kpi", label: "KPI و تیم‌ها", description: "داشبورد، اهداف و اعضا" },
  { id: "users", label: "کاربران", description: "دسترسی اعضای سازمان" },
  { id: "jalase", label: "جلسه‌نگار", description: "منوی دسته‌ها، اتصال اپ و دستگاه‌ها" },
  { id: "integrations", label: "اتصال‌ها", description: "کلید API و وب‌هوک" },
  { id: "messenger", label: "ربات‌های پیام‌رسان", description: "مدیریت ربات‌ها و اتصال گفتگوها" },
  { id: "data", label: "داده‌ها", description: "بک‌آپ، بازیابی و خروجی" },
] as const;

export default function AccountSettings() {
  const { session } = useAuth();
  const orgAdmin = isOrgAdmin(session?.role);
  const [searchParams, setSearchParams] = useSearchParams();
  const navRef = useRef<HTMLElement>(null);
  const requested = searchParams.get("tab");
  const tabs = (orgAdmin ? TABS : TABS.filter((item) => item.id === "jalase")).filter(item => hasPanelAccess(session, SETTINGS_ACCESS[item.id]));
  const tab = tabs.find((item) => item.id === requested)?.id ?? tabs[0]?.id;

  // The tab row scrolls at narrow widths; keep the active tab in view when the
  // page opens on a deep link (for example /account-settings?tab=data).
  useEffect(() => {
    navRef.current?.querySelector<HTMLElement>('[aria-current="page"]')?.scrollIntoView({ block: "nearest", inline: "center" });
  }, [tab]);

  if (!tab) return <p role="alert">دسترسی تنظیمات فعال نیست؛ از مدیر سازمان بخواهید بررسی کند.</p>;

  if (requested && requested !== tab) {
    const next = new URLSearchParams(searchParams);
    next.set("tab", tab);
    return <Navigate to={{ search: `?${next}` }} replace />;
  }

  function selectTab(nextTab: string) {
    const next = new URLSearchParams(searchParams);
    next.set("tab", nextTab);
    setSearchParams(next);
  }

  return <div className="space-y-4">
    <PageHeader title="تنظیمات حساب" description={orgAdmin ? "مدیریت معیارهای ارزیابی، KPI و تنظیمات سازمان" : "مدیریت اتصال‌های حساب کاربری"} actions={orgAdmin && hasPanelAccess(session, "reports") ? <Link className="btn-ghost" to="/scheduled-reports?tab=settings">تنظیم گزارش‌های زمان‌بندی‌شده</Link> : undefined} />
    <nav ref={navRef} className="panel-tabs" aria-label="بخش‌های تنظیمات حساب">
      {tabs.map((item) => <button key={item.id} type="button" title={orgAdmin ? item.description : "اپ جلسه‌نگار و دستگاه‌ها"} aria-current={tab === item.id ? "page" : undefined} onClick={() => selectTab(item.id)} className="panel-tab">
        <span className="panel-tab-label">{item.label}</span>
        <span className="panel-tab-desc">{orgAdmin ? item.description : "اپ جلسه‌نگار و دستگاه‌ها"}</span>
      </button>)}
    </nav>
    {tab === "scoring" ? <ScoreRubricSettings /> : null}
    {tab === "ai" ? <AiInstructionsPanel /> : null}
    {tab === "kpi" ? <KpiSettings embedded /> : null}
    {tab === "jalase" ? <div className="space-y-4"><JalaseNegarPairing />{orgAdmin ? <JalaseNegarMenuSettings /> : null}</div> : null}
    {orgAdmin && (tab === "users" || tab === "integrations") ? <Account key={tab} section={tab} /> : null}
    {tab === "messenger" ? <MessengerBotsSettings /> : null}
    {tab === "data" ? <OrganizationData /> : null}
  </div>;
}
