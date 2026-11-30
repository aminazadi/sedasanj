import { useEffect, useRef } from "react";
import { Navigate, useSearchParams } from "react-router-dom";
import { Icon, type IconifyIcon } from "@iconify/react";
import rocketIcon from "@iconify-icons/lucide/rocket";
import serverIcon from "@iconify-icons/lucide/server";
import historyIcon from "@iconify-icons/lucide/history";
import fileTextIcon from "@iconify-icons/lucide/file-text";
import { useAuth } from "../auth";
import { hasPanelAccess } from "../lib/panelAccess";
import { PageHeader } from "../components/PageHeader";
import Install from "./Install";
import FreepbxServers from "./FreepbxServers";
import ModuleChangelog from "./ModuleChangelog";
import ApiDocs from "./ApiDocs";

const TABS: ReadonlyArray<{ id: "setup" | "servers" | "releases" | "docs"; label: string; description: string; section: string; icon: IconifyIcon }> = [
  { id: "setup", label: "راه‌اندازی", description: "درخواست نصب و اتصال مرکز تلفن", section: "setup", icon: rocketIcon },
  { id: "servers", label: "سرورهای تلفنی (VoIP)", description: "وضعیت سرورها و نسخهٔ ماژول", section: "pbx_servers", icon: serverIcon },
  { id: "releases", label: "تغییرات نسخه‌ها", description: "نسخه‌های ماژول مرکز تلفن", section: "releases", icon: historyIcon },
  { id: "docs", label: "مستندات API", description: "قراردادهای ارسال تماس و گزارش‌ها", section: "api_docs", icon: fileTextIcon },
];

type TabId = (typeof TABS)[number]["id"];

export default function Setup() {
  const { session } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const navRef = useRef<HTMLElement>(null);
  const requested = searchParams.get("tab");
  const tabs = TABS.filter((item) => hasPanelAccess(session, item.section));
  const tab = tabs.find((item) => item.id === requested)?.id ?? tabs[0]?.id;
  const activeTab = TABS.find((item) => item.id === tab);
  // A session without setup access only reaches the docs tab; do not title that page "setup".
  const setupTitle = hasPanelAccess(session, "setup") ? "راه‌اندازی و اتصال" : activeTab?.label ?? "راه‌اندازی";

  // The tab row scrolls at narrow widths; keep the active tab in view when the
  // page opens on a deep link (for example /setup?tab=docs).
  useEffect(() => {
    navRef.current?.querySelector<HTMLElement>('[aria-current="page"]')?.scrollIntoView({ block: "nearest", inline: "center" });
  }, [tab]);

  if (!tab) return <p role="alert">دسترسی راه‌اندازی برای این حساب فعال نیست؛ از مدیر سازمان بخواهید بررسی کند.</p>;

  if (requested && requested !== tab) {
    const next = new URLSearchParams(searchParams);
    next.set("tab", tab);
    return <Navigate to={{ search: `?${next}` }} replace />;
  }

  function selectTab(nextTab: TabId) {
    const next = new URLSearchParams(searchParams);
    next.set("tab", nextTab);
    setSearchParams(next);
  }

  return (
    <div className="space-y-4">
      <PageHeader title={setupTitle} description={hasPanelAccess(session, "setup") ? "درخواست نصب، سرورهای تلفنی، تغییرات نسخه‌ها و مستندات API در یک صفحه" : activeTab?.description} />
      <nav ref={navRef} className="panel-tabs" aria-label="بخش‌های راه‌اندازی">
        {tabs.map((item) => (
          <button key={item.id} type="button" title={item.description} aria-current={tab === item.id ? "page" : undefined} onClick={() => selectTab(item.id)} className="panel-tab">
            <span className="panel-tab-label flex items-center gap-1.5"><Icon icon={item.icon} className="h-4 w-4" aria-hidden="true" />{item.label}</span>
            <span className="panel-tab-desc">{item.description}</span>
          </button>
        ))}
      </nav>
      {tab === "setup" ? <Install embedded /> : null}
      {tab === "servers" ? <FreepbxServers embedded /> : null}
      {tab === "releases" ? <ModuleChangelog embedded /> : null}
      {tab === "docs" ? <ApiDocs embedded /> : null}
    </div>
  );
}
