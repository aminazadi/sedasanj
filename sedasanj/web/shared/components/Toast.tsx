import {
  createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode,
} from "react";
import { createPortal } from "react-dom";
type Tone = "success" | "info" | "warning" | "error";
type Toast = { id: number; message: string; tone: Tone };
type Notify = (message: string | null | undefined, tone?: Tone) => void;
const ToastContext = createContext<Notify | null>(null);
const ICONS = {
  success: <><circle cx="12" cy="12" r="10" /><path d="m8 12 2.5 2.5L16 9" /></>,
  info: <><circle cx="12" cy="12" r="10" /><path d="M12 11v5m0-8h.01" /></>,
  warning: <><path d="M10.3 4.7 2.6 18a2 2 0 0 0 1.7 3h15.4a2 2 0 0 0 1.7-3L13.7 4.7a2 2 0 0 0-3.4 0Z" /><path d="M12 9v4m0 4h.01" /></>,
  error: <><circle cx="12" cy="12" r="10" /><path d="M12 8v4m0 4h.01" /></>,
};
const MAX_VISIBLE = 4;

export function useOptionalToast() {
  return useContext(ToastContext);
}

export function useToast() {
  const notify = useOptionalToast();
  if (!notify) throw new Error("Panel toast provider is missing");
  return notify;
}

export function ErrorToast({ message }: { message: string | null | undefined }) {
  const notify = useOptionalToast();
  useEffect(() => { notify?.(message, "error"); }, [message, notify]);
  return null;
}

function ToastCard({ toast, dismiss }: { toast: Toast; dismiss: (id: number) => void }) {
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  const remaining = useRef(toast.tone === "error" || toast.tone === "warning" ? 10000 : 6000);

  useEffect(() => {
    if (hovered || focused) return;
    const start = performance.now();
    const timer = window.setTimeout(() => dismiss(toast.id), remaining.current);
    return () => {
      window.clearTimeout(timer);
      remaining.current = Math.max(0, remaining.current - (performance.now() - start));
    };
  }, [dismiss, focused, hovered, toast.id]);

  return (
    <div className="panel-toast" data-tone={toast.tone}
      onMouseEnter={() => setHovered(true)} onMouseLeave={() => setHovered(false)}
      onFocus={() => setFocused(true)} onBlur={() => setFocused(false)}>
      <svg className="panel-toast__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        {ICONS[toast.tone]}
      </svg>
      <span role={toast.tone === "error" ? "alert" : undefined} dir="auto">{toast.message}</span>
      <button type="button" aria-label="بستن اعلان" onClick={() => dismiss(toast.id)}>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
          <path d="m6 6 12 12M18 6 6 18" />
        </svg>
      </button>
    </div>
  );
}

function useToastHost() {
  const [host, setHost] = useState<HTMLElement>(document.body);

  useEffect(() => {
    const updateHost = () => {
      // Keep notifications interactive inside the active native modal's top layer.
      const modals = document.querySelectorAll<HTMLDialogElement>("dialog:modal");
      setHost(modals[modals.length - 1] ?? document.body);
    };
    const observer = new MutationObserver((records) => {
      if (records.some(({ target, addedNodes, removedNodes }) =>
        target instanceof HTMLDialogElement ||
        [...addedNodes, ...removedNodes].some((node) =>
          node instanceof Element && (node.matches("dialog") || node.querySelector("dialog")),
        ),
      )) updateHost();
    });
    observer.observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ["open"] });
    updateHost();
    return () => observer.disconnect();
  }, []);

  return host;
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const nextId = useRef(0);
  const host = useToastHost();
  const notify = useCallback<Notify>((message, tone = "success") => {
    const text = message?.trim();
    if (!text) return;
    const toast = { id: ++nextId.current, message: text, tone };
    setToasts((current) => {
      if (current.some((item) => item.message === text && item.tone === tone)) return current;
      return [...current.slice(-(MAX_VISIBLE - 1)), toast];
    });
  }, []);
  const dismiss = useCallback((id: number) => {
    setToasts((current) => current.filter((toast) => toast.id !== id));
  }, []);

  return (
    <ToastContext.Provider value={notify}>
      {children}
      {createPortal(
        <div className="panel-toast-stack" dir="rtl">
          <div className="sr-only" role="status" aria-atomic="false" aria-relevant="additions">
            {toasts.filter((toast) => toast.tone !== "error").map((toast) =>
              <p key={toast.id}>{toast.message}</p>,
            )}
          </div>
          {toasts.map((toast) => <ToastCard key={toast.id} toast={toast} dismiss={dismiss} />)}
        </div>,
        host,
      )}
    </ToastContext.Provider>
  );
}
