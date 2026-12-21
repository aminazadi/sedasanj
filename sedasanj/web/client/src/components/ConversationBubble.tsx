import type { ReactNode } from "react";


type ConversationBubbleProps = {
  side: "user" | "assistant";
  children: ReactNode;
  header?: ReactNode;
  ariaLabel?: string;
  wide?: boolean;
  actions?: ReactNode;
  /** Distinguishes more than two speakers: tints the avatar (and the outline of the answering side). */
  accentColor?: string;
  transcript?: boolean;
};

function readableOn(hex: string): string {
  const value = hex.replace("#", "");
  if (value.length !== 6) return "#f7f4f1";
  const [red, green, blue] = [0, 2, 4].map((offset) => parseInt(value.slice(offset, offset + 2), 16));
  return (red * 299 + green * 587 + blue * 114) / 1000 > 150 ? "#000000" : "#f7f4f1";
}

function ConversationAvatar({ side, ariaLabel, accentColor }: Pick<ConversationBubbleProps, "side" | "ariaLabel" | "accentColor">) {
  const user = side === "user";
  const label = ariaLabel ?? (user ? "کاربر" : "دستیار");

  return (
    <span
      className={`assistant-message-avatar flex h-9 w-9 shrink-0 items-center justify-center border ${user ? "border-[color:var(--line)] bg-[var(--color-canvas)] text-[var(--color-primary)]" : "border-[var(--color-primary)] bg-[var(--color-primary)] text-white"}`}
      aria-label={label}
      title={label}
      style={accentColor ? { backgroundColor: accentColor, borderColor: accentColor, color: readableOn(accentColor) } : undefined}
    >
      <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        {user ? <><circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /></> : <><path d="M12 3v3" /><rect x="4" y="6" width="16" height="13" rx="3" /><path d="M8 11h.01M16 11h.01M9 15h6" /></>}
      </svg>
    </span>
  );
}

export default function ConversationBubble({ side, children, header, ariaLabel, wide = false, actions, accentColor, transcript }: ConversationBubbleProps) {
  const user = side === "user";
  const avatar = transcript && <ConversationAvatar side={side} ariaLabel={ariaLabel} accentColor={accentColor} />;
  const speaker = avatar && actions ? <span className="mb-8">{avatar}</span> : avatar;

  return (
    <div className={`flex w-full items-end gap-4 ${user ? "justify-end" : "justify-start"}`} dir="ltr">
      {!user && speaker}
      <div className={`flex flex-col ${transcript ? "max-w-[calc(85%_-_2.75rem)]" : wide ? "max-w-full" : "max-w-[85%]"} ${wide ? "w-full" : "w-fit"} ${user ? "items-end" : "items-start"}`}>
        <div
          dir="rtl"
          style={accentColor && !user ? { borderColor: accentColor } : undefined}
          className={`${transcript ? "assistant-message-bubble shadow-sm" : "hooshyar-message"} relative w-full break-words border px-4 py-3 leading-8 ${user ? "assistant-message-bubble-user border-[var(--color-primary)] bg-[var(--color-primary)] text-white" : "assistant-message-bubble-ai border-[color:var(--line)] bg-canvas text-[color:var(--ink)]"}`}
        >
          {!transcript && <span className="sr-only">{user ? "کاربر: " : "هوشیار: "}</span>}
          {header}
          {children}
        </div>
        {actions ? <div className="mt-1 flex min-h-7 w-full items-center justify-between gap-3" dir="ltr">{actions}</div> : null}
      </div>
      {user && speaker}
    </div>
  );
}
