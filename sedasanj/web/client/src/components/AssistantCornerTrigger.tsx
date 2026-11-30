import { useEffect, useRef, useState } from "react";
import AssistantMark from "./AssistantMark";

// The corner assistant stays out long enough to be noticed after load, then tucks
// itself into the screen edge and only pokes back out for pointer or keyboard attention.
const IDLE_TUCK_MS = 5200;
const REHIDE_MS = 2400;
// While hidden, the robot occasionally turns its head upright for a moment,
// like a cat looking around the wall, then lies back down.
const PEEK_FIRST_MS = 4200;
const PEEK_HOLD_MS = 2200;
const PEEK_EVERY_MS = 14000;

export default function AssistantCornerTrigger({ open, onOpen, label, hint, id }: { open: boolean; onOpen: () => void; label: string; hint: string; id?: string }) {
  const [tucked, setTucked] = useState(false);
  const [peeking, setPeeking] = useState(false);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const hoveredRef = useRef(false);
  const timerRef = useRef<number | null>(null);
  const peekTimerRef = useRef<number | null>(null);
  const peekEndRef = useRef<number | null>(null);

  function clearTimer() {
    if (timerRef.current !== null) window.clearTimeout(timerRef.current);
    timerRef.current = null;
  }

  function clearPeekTimers() {
    if (peekTimerRef.current !== null) window.clearTimeout(peekTimerRef.current);
    if (peekEndRef.current !== null) window.clearTimeout(peekEndRef.current);
    peekTimerRef.current = null;
    peekEndRef.current = null;
  }

  function stopPeek() {
    clearPeekTimers();
    setPeeking(false);
  }

  function startPeekLoop() {
    clearPeekTimers();
    if (window.matchMedia("(hover: none)").matches || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    setPeeking(false);
    const schedule = (delay: number) => {
      peekTimerRef.current = window.setTimeout(() => {
        if (hoveredRef.current || document.activeElement === buttonRef.current) return;
        setPeeking(true);
        peekEndRef.current = window.setTimeout(() => {
          setPeeking(false);
          schedule(PEEK_EVERY_MS);
        }, PEEK_HOLD_MS);
      }, delay);
    };
    schedule(PEEK_FIRST_MS);
  }

  function scheduleTuck(delay: number) {
    clearTimer();
    timerRef.current = window.setTimeout(() => {
      if (hoveredRef.current || document.activeElement === buttonRef.current) return;
      setTucked(true);
    }, delay);
  }

  useEffect(() => {
    clearTimer();
    if (open) {
      setTucked(false);
      return clearTimer;
    }
    scheduleTuck(IDLE_TUCK_MS);
    return clearTimer;
  }, [open]);

  useEffect(() => {
    if (!tucked || open) {
      stopPeek();
      return undefined;
    }
    startPeekLoop();
    return clearPeekTimers;
  }, [tucked, open]);

  return <button
    ref={buttonRef}
    id={id}
    type="button"
    className="quick-assistant-trigger fixed bottom-5 left-5 z-[65] inline-flex h-16 w-16 items-center justify-center focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--color-primary)]"
    data-open={open}
    data-tucked={tucked}
    data-peeking={peeking}
    onClick={onOpen}
    onPointerEnter={() => { hoveredRef.current = true; clearTimer(); stopPeek(); setTucked(false); }}
    onPointerLeave={() => { hoveredRef.current = false; if (!open) scheduleTuck(REHIDE_MS); }}
    onFocus={() => { clearTimer(); stopPeek(); setTucked(false); }}
    onBlur={() => { if (!open) scheduleTuck(REHIDE_MS); }}
    aria-label={label}
    aria-haspopup="dialog"
    aria-expanded={open}
    tabIndex={open ? -1 : 0}
  >
    <span className="quick-assistant-mark-wrap" aria-hidden="true">
      <span className="quick-assistant-robot"><AssistantMark className="h-16 w-16 drop-shadow-[0_10px_20px_rgba(34,55,32,0.35)]" /></span>
    </span>
    <span className="quick-assistant-hint" aria-hidden="true">{hint}</span>
  </button>;
}
