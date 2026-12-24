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

export default function ConversationBubble({ side, children, header, wide = false, actions, accentColor, transcript }: ConversationBubbleProps) {
  const user = side === "user";
  const avatar = null;
  const speaker = avatar && actions ? <span className="mb-8">{avatar}</span> : avatar;

  return (
    <div className={`flex w-full items-end gap-4 ${user ? "justify-end" : "justify-start"}`} dir="ltr">
      {!user && speaker}
      <div className={`flex flex-col ${transcript ? "max-w-[calc(85%_-_2.75rem)]" : wide ? "max-w-full" : "max-w-[85%]"} ${wide ? "w-full" : "w-fit"} ${user ? "items-end" : "items-start"}`}>
        <div
          dir="rtl"
          style={accentColor && !user ? { borderColor: accentColor } : undefined}
          className={`${transcript ? "shadow-sm assistant-message-no-tail" : "hooshyar-message"} relative w-full break-words border px-4 py-3 leading-8 ${user ? "assistant-message-bubble-user border-[var(--color-primary)] bg-[var(--color-primary)] text-white" : "assistant-message-bubble-ai border-[color:var(--line)] bg-canvas text-[color:var(--ink)]"}`}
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
