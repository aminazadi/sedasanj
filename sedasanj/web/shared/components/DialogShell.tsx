import type { CSSProperties, ReactNode, RefObject } from "react";

/**
 * The panel's main dialog shell, shared by the form dialogs and social sign-in:
 * a close action, optional artwork above the title, the form body, and an
 * action bar that stays pinned to the bottom edge while a long dialog scrolls.
 * Each app styles it with its own dialog classes (`demo-dialog` in the client,
 * `social-dialog` for social sign-in in both apps).
 */
export default function DialogShell({
  dialogRef, open = true, title, titleId, className, formClassName, style,
  artwork, description, error, busy = false, closeOnBackdrop = true,
  onSubmit, onCancel, onClose, children, actions,
}: {
  dialogRef?: RefObject<HTMLDialogElement>;
  open?: boolean;
  title: ReactNode;
  titleId?: string;
  className: string;
  formClassName: string;
  style?: CSSProperties;
  /** Illustration shown above the title, like the sign-in and quick-demo dialogs. */
  artwork?: ReactNode;
  description?: ReactNode;
  error?: ReactNode;
  busy?: boolean;
  closeOnBackdrop?: boolean;
  onSubmit: () => void;
  onCancel?: () => void;
  onClose: () => void;
  children: ReactNode;
  /** Buttons for the sticky bottom bar. */
  actions?: ReactNode;
}) {
  return (
    <dialog
      ref={dialogRef}
      className={className}
      style={style}
      aria-labelledby={titleId}
      onCancel={(event) => {
        event.preventDefault();
        if (busy) return;
        (onCancel ?? onClose)();
      }}
      onClick={(event) => {
        if (closeOnBackdrop && event.target === dialogRef?.current && !busy) onClose();
      }}
    >
      {open ? <>
        <button className="demo-dialog-close" aria-label="بستن" type="button" onClick={onClose} disabled={busy}>
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true" focusable="false"><path d="m6 6 12 12M18 6 6 18" /></svg>
        </button>
        {artwork}
        <form className={formClassName} dir="rtl" onSubmit={(event) => { event.preventDefault(); onSubmit(); }}>
          <h2 id={titleId}>{title}</h2>
          {description}
          {error}
          {children}
          {actions ? <div className="demo-dialog-actions">{actions}</div> : null}
        </form>
      </> : null}
    </dialog>
  );
}
