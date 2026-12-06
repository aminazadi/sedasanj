import { useEffect, useId, useRef, type ReactNode } from "react";
import { ErrorBox } from "./Widgets";

export function FormDialog({ open, title, error, onClose, children }: {
  open: boolean;
  title: string;
  error: string | null;
  onClose: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useEffect(() => {
    const dialog = ref.current;
    if (open && dialog && !dialog.open) dialog.showModal();
    if (!open && dialog?.open) dialog.close();
  }, [open]);

  return (
    <dialog ref={ref} dir="rtl" aria-labelledby={titleId} className="m-auto max-h-[90dvh] w-[min(92vw,56rem)] overflow-auto rounded-none border border-slate-200 bg-canvas p-4 text-slate-900 backdrop:bg-slate-950/60"
      onCancel={(event) => { event.preventDefault(); onClose(); }}>
        <header className="mb-3 flex items-center justify-between gap-3">
          <h2 id={titleId} className="text-lg font-bold">{title}</h2>
          <button type="button" className="btn-ghost rounded-none" onClick={onClose}>بستن</button>
        </header>
        <ErrorBox message={error} />
        {children}
    </dialog>
  );
}
