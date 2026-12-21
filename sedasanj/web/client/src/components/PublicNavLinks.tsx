import { useEffect } from "react";
import { Link, useLocation } from "react-router-dom";
import { Icon, type IconName } from "./SiteIcon";

export const PUBLIC_NAV_ITEMS: ReadonlyArray<{ to: string; icon: IconName; label: string }> = [
  { to: "/#features", icon: "layers", label: "امکانات" },
  { to: "/#pricing", icon: "chart", label: "پلن‌ها" },
  { to: "/jalase-negar", icon: "phone", label: "جلسه‌نگار" },
  { to: "/solutions", icon: "brain", label: "راهکارهای سازمانی" },
  { to: "/help", icon: "tasks", label: "مقالات" },
  { to: "/about", icon: "users", label: "درباره ما" },
  { to: "/contact", icon: "phone", label: "تماس با ما" },
];

/** Scrolls to the section named in the URL hash once the landing page has rendered. */
export function usePublicHashScroll() {
  const { pathname, hash } = useLocation();
  useEffect(() => {
    if (!hash) return undefined;
    let id: string;
    try {
      id = decodeURIComponent(hash.slice(1));
    } catch {
      return;
    }
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const frame = requestAnimationFrame(() => {
      document.getElementById(id)?.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
    });
    return () => cancelAnimationFrame(frame);
  }, [pathname, hash]);
}

export default function PublicNavLinks({ onNavigate, currentPath }: { onNavigate?: () => void; currentPath?: string }) {
  return <>
    {PUBLIC_NAV_ITEMS.map((item) => {
      const isPageRoute = item.to.startsWith("/") && !item.to.includes("#");
      return <Link key={item.to} to={item.to} onClick={onNavigate} aria-current={isPageRoute && currentPath === item.to ? "page" : undefined}>
        <Icon name={item.icon} size={16}/><span>{item.label}</span>
      </Link>;
    })}
  </>;
}
