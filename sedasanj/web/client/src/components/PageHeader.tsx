import { srcSetFor } from "../lib/imageSources";
import type { ReactNode } from "react";
import { useContext, useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { useLocation } from "react-router-dom";
import { artForPath } from "./pageArt";
import { MobileHeaderActionsContext } from "./Layout";

export function RefreshButton({ label, loading, disabled, onClick }: {
  label: string;
  loading: boolean;
  disabled?: boolean;
  onClick: () => void;
}) {
  return (
    <button type="button" className="btn-ghost flex h-10 w-10 items-center justify-center !p-0"
      onClick={onClick} disabled={loading || disabled} aria-busy={loading}
      aria-label={loading ? `در حال ${label}` : label} title={label}>
      <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="square" aria-hidden="true">
        <path d="M20 11a8 8 0 0 0-14-4.5L4 9" /><path d="M4 4v5h5" />
        <path d="M4 13a8 8 0 0 0 14 4.5L20 15" /><path d="M20 20v-5h-5" />
      </svg>
    </button>
  );
}

export function PageHeader({ title, description, actions }: { title: ReactNode; description?: ReactNode; actions?: ReactNode }) {
  const art = artForPath(useLocation().pathname);
  const container = useContext(MobileHeaderActionsContext);
  const [isMobile, setIsMobile] = useState(() => typeof window !== "undefined" && window.matchMedia("(max-width: 1023px)").matches);
  useEffect(() => {
    if (typeof window === "undefined") return;
    const media = window.matchMedia("(max-width: 1023px)");
    const handler = (event: MediaQueryListEvent) => setIsMobile(event.matches);
    media.addEventListener("change", handler);
    return () => media.removeEventListener("change", handler);
  }, []);

  // On mobile the page title already lives in the sticky header, so the in-body hero is redundant;
  // its actions are portalled into that header as icon buttons instead.
  if (isMobile && container) {
    if (!actions) return null;
    return createPortal(actions, container);
  }

  return (
    <header className="panel-hero">
      {art ? <img className={`panel-hero__art panel-hero__art--${art.fit}`} src={art.src} srcSet={srcSetFor(art.src)} sizes="(max-width: 767px) 100vw, 70vw" width={1200} height={720} alt="" aria-hidden="true" decoding="async" /> : null}
      <div className="panel-hero__body">
        <h1 className="text-xl font-black">{title}</h1>
        {description ? <p className="mt-1 text-sm text-slate-500">{description}</p> : null}
      </div>
      {actions ? <div className="panel-hero__actions">{actions}</div> : null}
    </header>
  );
}