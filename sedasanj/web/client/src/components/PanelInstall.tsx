import { useId, useRef, useState, useSyncExternalStore } from "react";
import { createPortal } from "react-dom";
import { Icon } from "@iconify/react";
import downloadIcon from "@iconify-icons/lucide/download";
import { createPanelInstall, isAppleMobile } from "../lib/panelInstall";

// Capture the one-shot event before authentication and sidebar rendering finish.
const panel = createPanelInstall(window);

export default function PanelInstall({ collapsed }: { collapsed: boolean }) {
  const mode = useSyncExternalStore(panel.subscribe, panel.snapshot);
  const dialog = useRef<HTMLDialogElement>(null);
  const title = useId();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  if (mode === "hidden") return null;

  async function install() {
    setBusy(true);
    const result = await panel.install();
    setBusy(false);
    setFailed(result === "panel_install_failed");
    if (result === "accepted" || result === "dismissed") dialog.current?.close();
  }

  return <>
    <button type="button" aria-haspopup="dialog" aria-label="نصب صداسنج" title="نصب صداسنج"
      className={`sidebar-nav-item relative flex w-full items-center py-2.5 text-sm text-brand-on-dark/85 hover:text-white ${collapsed ? "justify-center" : "gap-3 px-3"}`}
      onClick={() => { setFailed(false); dialog.current?.showModal(); }}>
      <Icon icon={downloadIcon} width={20} />
      {!collapsed && "نصب صداسنج"}
    </button>
    {createPortal(
      <dialog ref={dialog} aria-labelledby={title} dir="rtl"
        onKeyDown={event => { if (event.key === "Escape") event.stopPropagation(); }}
        className="!rounded-none m-auto w-[min(26rem,92vw)] border border-slate-200 bg-canvas p-5 text-right text-sm leading-7 text-slate-700 shadow-xl backdrop:bg-black/50">
        <div className="flex items-center gap-3">
          <img src="/panel-192.png" alt="" width="44" height="44" />
          <h2 id={title} className="text-lg font-bold text-slate-900">نصب صداسنج</h2>
        </div>
        <p className="my-4">با یک لمس روی آیکون صداسنج، پنل را در پنجره‌ای جدا باز کنید. برای استفاده به اینترنت نیاز دارید.</p>
        {failed && <p role="alert" className="mb-3 text-red-600">نصب شروع نشد. مراحل زیر را دنبال کنید یا <a className="underline" href="/help/errors/panel_install_failed">راهنمای نصب</a> را ببینید.</p>}
        {!busy && mode === "manual" && (
          !window.isSecureContext ? <p>برای نصب، پنل را با اتصال امن <bdi>HTTPS</bdi> باز کنید.</p>
          : isAppleMobile(navigator) ? <ol className="list-decimal space-y-1 bg-slate-50 p-3 pr-8">
            <li>پنل را در Safari باز کنید و «اشتراک‌گذاری» (Share) را بزنید.</li>
            <li>«افزودن به صفحهٔ اصلی» (Add to Home Screen) را انتخاب کنید.</li>
            <li>اگر گزینهٔ Open as Web App را می‌بینید، آن را روشن کنید و Add را بزنید.</li>
          </ol> : <p className="bg-slate-50 p-3">در منوی مرورگر گزینهٔ «نصب برنامه» یا «افزودن به صفحهٔ اصلی» را انتخاب کنید. اگر این گزینه را نمی‌بینید، ابتدا برنامه‌های نصب‌شده را بررسی کنید یا پنل را در Chrome یا Edge باز کنید.</p>
        )}
        <div className="mt-5 flex gap-2">
          {(mode === "ready" || busy) && <button type="button" className="btn flex-1 !rounded-none" disabled={busy} onClick={install}>{busy ? "در انتظار تأیید…" : "نصب صداسنج"}</button>}
          <button type="button" className="btn-ghost !rounded-none" onClick={() => dialog.current?.close()}>{mode === "ready" ? "فعلاً نه" : "بستن"}</button>
        </div>
      </dialog>, document.body)}
  </>;
}
