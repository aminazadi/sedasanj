import { cssImageSetFor } from "../lib/imageSources";
import { useEffect, useState, type CSSProperties, type ReactNode } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";
import logo from "../assets/logo-small-fa.webp";
import { artForPath } from "./pageArt";

type NavigationGroup = {
  label: string;
  items: Array<{ to: string; label: string; icon: ReactNode }>;
};

const icons = {
  dashboard: <><path d="M3 13h8V3H3v10ZM13 21h8V11h-8v10ZM3 21h8v-6H3v6ZM13 9h8V3h-8v6Z" /></>,
  users: <><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" /></>,
  database: <><ellipse cx="12" cy="5" rx="9" ry="3" /><path d="M3 5v14c0 1.66 4.03 3 9 3s9-1.34 9-3V5M3 12c0 1.66 4.03 3 9 3s9-1.34 9-3" /></>,
  book: <><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2Z" /></>,
  repeat: <><path d="M20 12a8 8 0 1 1-2.34-5.66L20 8.68M20 4v4.68h-4.68" /></>,
  card: <><rect width="20" height="14" x="2" y="5" rx="2" /><path d="M2 10h20M6 15h2" /></>,
  package: <><path d="m21 8-9-5-9 5 9 5 9-5ZM3 8v8l9 5 9-5V8M12 13v8" /></>,
  chart: <><path d="M3 3v18h18M7 16l4-5 4 3 5-7M17 7h3v3" /></>,
  tool: <><path d="M14.7 6.3a4 4 0 0 0-5-5L7.4 3.6l3 3 2.3-2.3M5.5 8.5l-3.8 3.8a2.4 2.4 0 0 0 0 3.4l6.6 6.6a2.4 2.4 0 0 0 3.4 0l3.8-3.8M14 12l6.3 6.3a2.4 2.4 0 0 1-3.4 3.4l-6.3-6.3" /></>,
  jobs: <><rect width="18" height="18" x="3" y="3" rx="2" /><path d="M9 3v18m5-13 3 4-3 4" /></>,
  logs: <><rect width="18" height="16" x="3" y="4" rx="2" /><path d="m7 9 3 3-3 3M13 15h4" /></>,
  file: <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8ZM14 2v6h6M8 13h8M8 17h6" /></>,
  staff: <><circle cx="12" cy="8" r="4" /><path d="M5 21a7 7 0 0 1 14 0M18 5h4M20 3v4" /></>,
  upload: <><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12" /></>,
  server: <><rect width="20" height="8" x="2" y="2" rx="2" /><rect width="20" height="8" x="2" y="14" rx="2" /><path d="M6 6h.01M6 18h.01" /></>,
  settings: <><circle cx="12" cy="12" r="3" /><path d="M19.4 15a1.7 1.7 0 0 0 .34 1.88l.06.06-2.83 2.83-.06-.06A1.7 1.7 0 0 0 15 19.4a1.7 1.7 0 0 0-1.4 1.6H9.6A1.7 1.7 0 0 0 8 19.4a1.7 1.7 0 0 0-1.88.34l-.06.06-2.83-2.83.06-.06A1.7 1.7 0 0 0 4.6 15 1.7 1.7 0 0 0 3 13.6V10.4A1.7 1.7 0 0 0 4.6 9a1.7 1.7 0 0 0-.34-1.88l-.06-.06 2.83-2.83.06.06A1.7 1.7 0 0 0 9 4.6 1.7 1.7 0 0 0 10.4 3h3.2A1.7 1.7 0 0 0 15 4.6a1.7 1.7 0 0 0 1.88-.34l.06-.06 2.83 2.83-.06.06A1.7 1.7 0 0 0 19.4 9a1.7 1.7 0 0 0 1.6 1.4v3.2a1.7 1.7 0 0 0-1.6 1.4Z" /></>,
};

const NAVIGATION: NavigationGroup[] = [
  { label: "نمای کلی", items: [{ to: "/", label: "داشبورد", icon: icons.dashboard }] },
  {
    label: "مدیریت سازمان‌ها",
    items: [
      { to: "/tenants", label: "سازمان‌ها", icon: icons.users },
      { to: "/users", label: "کاربران", icon: icons.users },
      { to: "/tenant-databases", label: "دیتابیس سازمان‌ها", icon: icons.database },
      { to: "/staff", label: "کاربران ادمین", icon: icons.staff },
    ],
  },
  {
    label: "فروش و درآمد",
    items: [
      { to: "/plans", label: "پلن‌ها", icon: icons.book },
      { to: "/subscriptions", label: "اشتراک‌ها", icon: icons.repeat },
      { to: "/commerce", label: "سفارش و پرداخت", icon: icons.card },
      { to: "/packages", label: "بسته‌های اعتبار", icon: icons.package },
      { to: "/token-packages", label: "بسته‌های توکن", icon: icons.package },
      { to: "/sales", label: "فروش و سرنخ‌ها", icon: icons.chart },
      { to: "/installations", label: "نصب و استقرار", icon: icons.tool },
    ],
  },
  {
    label: "ماژول FreePBX",
    items: [
      { to: "/module-releases", label: "نسخه‌ها و تغییرات", icon: icons.upload },
      { to: "/module-fleet", label: "سرورهای FreePBX", icon: icons.server },
    ],
  },
  {
    label: "جلسه‌نگار اندروید",
    items: [
      { to: "/jalase-negar-push", label: "پوش جلسه‌نگار", icon: icons.upload },
      { to: "/jalase-negar-releases", label: "نسخه‌های جلسه‌نگار", icon: icons.upload },
      { to: "/jalase-negar-downloads", label: "دانلود جلسه‌نگار", icon: icons.upload },
      { to: "/jalase-negar-categories", label: "دسته‌های تبدیل جلسه‌نگار", icon: icons.file },
      { to: "/jalase-negar-badges", label: "نشان‌های جلسه‌نگار", icon: icons.file },
      { to: "/jalase-negar-customers", label: "مشتریان جلسه‌نگار", icon: icons.chart },
      { to: "/jalase-negar-store", label: "محصولات مارکت جلسه‌نگار", icon: icons.file },
      { to: "/model-releases", label: "مدل‌های یادگیری", icon: icons.upload },
    ],
  },
  {
    label: "مرکز راهنما",
    items: [
      { to: "/help/articles", label: "مقاله‌ها", icon: icons.book },
      { to: "/help/error-codes", label: "کدهای خطا", icon: icons.file },
      { to: "/help/categories", label: "دسته‌ها", icon: icons.package },
      { to: "/help/media", label: "تصویر و ویدئو", icon: icons.upload },
    ],
  },
  {
    label: "محتوای سایت",
    items: [
      { to: "/site-pages", label: "درباره، تماس و قوانین", icon: icons.file },
      { to: "/jalase-negar-intro", label: "معرفی صداسنج در جلسه‌نگار", icon: icons.file },
    ],
  },
  {
    label: "سیستم",
    items: [
      { to: "/jobs", label: "عملیات پردازش", icon: icons.jobs },
      { to: "/logs", label: "کنسول لاگ", icon: icons.logs },
      { to: "/audit", label: "گزارش رویدادها", icon: icons.file },
      { to: "/payment-gateways", label: "درگاه‌های پرداخت", icon: icons.card },
      { to: "/commerce-settings", label: "تنظیمات تجاری", icon: icons.settings },
      { to: "/messenger-default-bots", label: "پیام‌رسان‌ها", icon: icons.settings },
      { to: "/settings", label: "تنظیمات", icon: icons.settings },
      { to: "/settings/platform-backups", label: "پشتیبان‌گیری و بازیابی", icon: icons.database },
    ],
  },
];

function MenuIcon({ close = false }: { close?: boolean }) {
  return (
    <svg className="h-6 w-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
      {close ? <><path d="m18 6-12 12" /><path d="m6 6 12 12" /></> : <><path d="M4 6h16" /><path d="M4 12h16" /><path d="M4 18h16" /></>}
    </svg>
  );
}

function Sidebar({ closeMenu }: { closeMenu?: () => void }) {
  const { session, logout } = useAuth();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [search, setSearch] = useState("");
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});
  const query = search.trim();

  return (
    <div className="panel-sidebar flex h-full flex-col overflow-hidden text-white">
      <div className="relative flex h-[96px] shrink-0 items-center justify-center border-b border-[var(--brand-rose-pale)] px-5">
        <img className="w-36 invert mix-blend-screen" src={logo} alt="صدا سنج" />
        {closeMenu && (
          <button type="button" className="absolute left-4 p-2 text-brand-on-dark transition hover:bg-[var(--brand-rose-pale)] hover:text-[var(--brand-plum)]" onClick={closeMenu} aria-label="بستن منو">
            <MenuIcon close />
          </button>
        )}
      </div>

      <nav className="sidebar-scroll flex-1 overflow-y-auto px-3 py-5" aria-label="منوی اصلی">
        <input type="search" className="input mb-3 rounded-none" aria-label="جست‌وجوی منو"
          placeholder="جست‌وجوی منو" value={search} onChange={(event) => setSearch(event.target.value)} />
        {NAVIGATION.map((group) => {
          const items = group.items.filter((item) => (item.to !== "/jalase-negar-push" && item.to !== "/jalase-negar-intro" && item.to !== "/jalase-negar-downloads" && item.to !== "/jalase-negar-categories" && item.to !== "/jalase-negar-badges" && item.to !== "/jalase-negar-store" && item.to !== "/logs" && item.to !== "/settings/platform-backups") || session?.role === "super_admin")
            .filter((item) => !query || group.label.includes(query) || item.label.includes(query));
          if (!items.length) return null;
          const active = (pathname === "/messenger-settings" && items.some(({ to }) => to === "/messenger-default-bots")) || items.some(({ to }) => pathname === to || (to !== "/" && pathname.startsWith(to + "/")));
          const open = Boolean(query) || (expanded[group.label] ?? active);
          const standalone = group.items.length === 1;
          return (
          <div className="mb-2" key={group.label}>
            {!standalone && <button type="button" className="flex w-full justify-between px-3 py-2 text-sm"
              aria-expanded={open} disabled={Boolean(query)}
              onClick={() => setExpanded((previous) => ({ ...previous, [group.label]: !open }))}>
              {group.label}<span aria-hidden="true">{open ? "−" : "+"}</span>
            </button>}
            <div className="space-y-1" hidden={!open && !standalone}>
              {items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === "/"}
                  className={({ isActive }) => `sidebar-nav-item group flex items-center gap-3 px-3 py-2.5 text-sm transition-colors duration-200 ${isActive ? "bg-[var(--brand-on-dark)] font-bold text-[var(--brand-plum)]" : "text-brand-on-dark"}`}
                >
                  {({ isActive }) => (
                    <>
                      <svg className={`h-5 w-5 shrink-0 ${isActive ? "text-[var(--brand-plum)]" : "text-[var(--brand-rose-pale)] transition group-hover:text-brand-on-dark"}`} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{item.icon}</svg>
                      <span className="truncate">{item.label}</span>
                      {isActive && <span className="mr-auto h-1.5 w-1.5 shrink-0 bg-[var(--brand-plum)]" />}
                    </>
                  )}
                </NavLink>
              ))}
            </div>
          </div>
          );
        })}
      </nav>

      <div className="shrink-0 border-t border-[var(--brand-rose-pale)] p-3">
        <div className="flex items-center gap-3 p-3 text-brand-on-dark">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center bg-[var(--brand-on-dark)] text-sm font-bold text-[var(--brand-plum)]">{session?.role?.slice(0, 2).toUpperCase() || "AD"}</div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-medium">مدیر سامانه</p>
            <p className="truncate text-xs text-brand-on-dark">{session?.role}</p>
          </div>
          <button
            type="button"
            className="p-2 text-brand-on-dark transition hover:bg-[var(--brand-on-dark)] hover:text-[var(--brand-plum)]"
            aria-label="خروج از حساب کاربری"
            title="خروج"
            onClick={async () => {
              await logout();
              navigate("/login");
            }}
          >
            <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m10 17 5-5-5-5M15 12H3M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4" /></svg>
          </button>
        </div>
      </div>
    </div>
  );
}

const ADMIN_PAGE_TITLES: Record<string, string> = Object.fromEntries(
  NAVIGATION.flatMap((group) => group.items.map((item) => [item.to, item.label])),
);

function adminPageTitle(pathname: string) {
  if (ADMIN_PAGE_TITLES[pathname]) return ADMIN_PAGE_TITLES[pathname];
  // detail pages such as /tenants/123 belong to their list
  const base = "/" + pathname.split("/").filter(Boolean)[0];
  if (ADMIN_PAGE_TITLES[base]) return ADMIN_PAGE_TITLES[base];
  return "پنل مدیریت";
}

export default function Layout({ children }: { children: ReactNode }) {
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);
  const pageTitle = adminPageTitle(location.pathname);

  useEffect(() => setMenuOpen(false), [location.pathname]);

  useEffect(() => {
    if (!menuOpen) return;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setMenuOpen(false);
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", closeOnEscape);
    };
  }, [menuOpen]);

  return (
    <div className="panel-shell min-h-screen lg:pr-72">
      <aside className="fixed inset-y-0 right-0 z-40 hidden w-72 lg:block"><Sidebar /></aside>

      <div className={`fixed inset-0 z-50 lg:hidden ${menuOpen ? "pointer-events-auto" : "pointer-events-none"}`} aria-hidden={!menuOpen}>
        <button type="button" className={`absolute inset-0 bg-slate-950/60 backdrop-blur-sm transition-opacity duration-300 ${menuOpen ? "opacity-100" : "opacity-0"}`} onClick={() => setMenuOpen(false)} aria-label="بستن منو" tabIndex={menuOpen ? 0 : -1} />
        <aside id="admin-mobile-menu" className={`absolute inset-y-0 right-0 w-[min(88vw,19rem)] shadow-2xl transition-transform duration-300 ease-out ${menuOpen ? "visible translate-x-0" : "invisible translate-x-full"}`} role="dialog" aria-modal="true" aria-label="منوی مدیریت">
          <Sidebar closeMenu={() => setMenuOpen(false)} />
        </aside>
      </div>

      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-canvas/90 backdrop-blur-xl lg:hidden">
        <div className="flex h-14 items-center gap-3 px-3 sm:px-6">
          <button type="button" className="flex h-10 w-10 items-center justify-center rounded-xl border border-slate-200 bg-canvas text-slate-700 shadow-sm transition hover:border-brand-200 hover:bg-brand-50 hover:text-brand-600" onClick={() => setMenuOpen(true)} aria-expanded={menuOpen} aria-controls="admin-mobile-menu" aria-label="نمایش منو">
            <MenuIcon />
          </button>
          <div className="h-9 w-9 rounded-xl border border-slate-100 bg-canvas p-1 shadow-sm"><img className="h-full w-full object-contain" src={logo} alt="" /></div>
          <div>
            <p className="text-sm font-bold text-slate-900">{pageTitle}</p>
            <p className="text-[11px] text-slate-500">صدا سنج</p>
          </div>
        </div>
      </header>

      <main className="admin-main w-full min-w-0 px-3 py-3 sm:px-6 sm:py-7 lg:px-8 lg:py-8" style={{ "--page-art": cssImageSetFor(artForPath(location.pathname)) } as CSSProperties}>{children}</main>
    </div>
  );
}
