import { createPortal } from "react-dom";
import { useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { MobileHeaderActionsContext } from "./Layout";

export default function DocumentHeader({ title, metadata, status, actions, children }: {
  title: string;
  metadata: ReactNode;
  status?: ReactNode;
  actions: ReactNode;
  children?: ReactNode;
}) {
  const container = useContext(MobileHeaderActionsContext);
  const [isMobile, setIsMobile] = useState(() => (typeof window !== "undefined" && typeof window.matchMedia === "function" ? window.matchMedia("(max-width: 1023px)").matches : false));
  useEffect(() => {
    if (typeof window === "undefined") return;
    const mq = window.matchMedia("(max-width: 1023px)");
    const handler = () => setIsMobile(mq.matches);
    mq.addEventListener("change", handler);
    return () => mq.removeEventListener("change", handler);
  }, []);
  const portalled = isMobile && !!container && !!actions;
  return <section className="call-detail-hero document-header card relative overflow-visible !p-0">
    <div className="absolute inset-x-0 top-0 h-1 bg-[var(--color-primary)]" />
    <div className="p-4 sm:p-5">
      <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
        <div className="min-w-0">
          <div className="mb-3">
            <h1 className="min-w-0 break-words text-xl font-semibold sm:text-2xl">{title}</h1>
          </div>
          <div className="document-header-meta flex flex-wrap items-center gap-x-5 gap-y-2 text-xs">{status}{metadata}</div>
        </div>
        {portalled ? null : <div className="flex shrink-0 flex-wrap items-center gap-2">{actions}</div>}
      </div>
      {children}
    </div>
    {portalled && container ? createPortal(actions, container) : null}
  </section>;
}
