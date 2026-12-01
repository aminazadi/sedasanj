import { useEffect, useId, useLayoutEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import chevronDownUrl from "@cbi/web-shared/assets/chevron-down.webp";
import { selectPosition } from "../lib/selectPosition";

import { searchSelectOptions, type SearchSelectOption } from "../lib/searchSelectOptions";
export type { SearchSelectOption } from "../lib/searchSelectOptions";

interface Props {
  options: SearchSelectOption[];
  value: string;
  onChange: (value: string) => void;
  /** Label of the "nothing selected" entry; it is hidden when empty. */
  emptyLabel?: string;
  allowEmpty?: boolean;
  searchPlaceholder?: string;
  ariaLabel: string;
  disabled?: boolean;
  selectedLabel?: string;
  /** When provided, search and pagination are handled by the caller's API. */
  onSearchChange?: (term: string) => void;
  loading?: boolean;
  error?: string | null;
  onRetry?: () => void;
  pagination?: {
    hasPrevious: boolean;
    hasNext: boolean;
    onPrevious: () => void;
    onNext: () => void;
  };
}

/** Dropdown with a search box; keyboard: arrows move, Enter selects, Escape closes. */
export default function SearchSelect({ options, value, onChange, emptyLabel = "بدون انتخاب", allowEmpty = true, searchPlaceholder = "جستجو…", ariaLabel, disabled, selectedLabel, onSearchChange, loading = false, error, onRetry, pagination }: Props) {
  const [open, setOpen] = useState(false);
  const [term, setTerm] = useState("");
  const [active, setActive] = useState(0);
  const rootRef = useRef<HTMLDivElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const [position, setPosition] = useState<ReturnType<typeof selectPosition> | null>(null);
  const listId = useId();

  const visible = useMemo(() => searchSelectOptions(options, term, {
    remote: Boolean(onSearchChange), emptyLabel, allowEmpty,
  }), [options, term, emptyLabel, allowEmpty, onSearchChange]);

  const selected = options.find((option) => option.value === value);

  useEffect(() => {
    if (!open) return;
    searchRef.current?.focus();
    const close = (event: MouseEvent) => {
      if (!rootRef.current?.contains(event.target as Node) && !menuRef.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [open]);

  useLayoutEffect(() => {
    if (!open) return;
    const update = () => {
      if (triggerRef.current) {
        setPosition(selectPosition(triggerRef.current.getBoundingClientRect(), window.innerWidth, window.innerHeight));
      }
    };
    update();
    window.addEventListener("resize", update);
    window.addEventListener("scroll", update, true);
    return () => {
      window.removeEventListener("resize", update);
      window.removeEventListener("scroll", update, true);
    };
  }, [open]);

  useEffect(() => setActive(0), [term, open, options]);
  useEffect(() => { if (disabled) setOpen(false); }, [disabled]);

  function toggle() {
    setTerm("");
    if (!open) onSearchChange?.("");
    setOpen((current) => !current);
  }

  function choose(next: string) {
    if (disabled || loading || error) return;
    setOpen(false);
    triggerRef.current?.focus();
    if (next !== value) onChange(next);
  }

  function onKeyDown(event: React.KeyboardEvent) {
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      setOpen(false);
      triggerRef.current?.focus();
    }
    else if (event.key === "ArrowDown") {
      event.preventDefault();
      setActive((index) => Math.max(0, Math.min(index + 1, visible.length - 1)));
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActive((index) => Math.max(index - 1, 0));
    } else if (event.key === "Enter") {
      event.preventDefault();
      const option = visible[active];
      if (option && !loading && !error) choose(option.value);
    }
  }

  return (
    <div ref={rootRef} className="relative" onKeyDown={open ? onKeyDown : undefined}>
      <button
        ref={triggerRef}
        type="button"
        className="input flex items-center justify-between gap-2 text-start"
        aria-label={ariaLabel}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={open ? listId : undefined}
        disabled={disabled}
        onClick={toggle}
      >
        <span className={(selected || selectedLabel) ? "truncate" : "truncate text-neutral-400"}>{selected?.label ?? selectedLabel ?? (emptyLabel || "—")}</span>
        <img src={chevronDownUrl} alt="" aria-hidden="true" width={20} height={20} className="h-5 w-5 shrink-0" />
      </button>
      {open ? createPortal(
        <div
          ref={menuRef}
          dir="rtl"
          className="fixed z-[10000] flex flex-col border border-[color:var(--line)] bg-[var(--color-canvas)] text-start shadow-lg"
          style={{ ...position, visibility: position ? "visible" : "hidden" }}
          onKeyDown={(event) => {
            event.stopPropagation();
            if ((event.target as HTMLElement).closest("button") && event.key !== "Escape") return;
            onKeyDown(event);
          }}
        >
          <input
            ref={searchRef}
            className="input shrink-0 border-0 border-b border-[color:var(--line)] bg-[var(--color-canvas)]"
            type="search"
            placeholder={searchPlaceholder}
            aria-label={searchPlaceholder}
            value={term}
            onChange={(event) => {
              setTerm(event.target.value);
              onSearchChange?.(event.target.value);
            }}
          />
          {loading ? <p role="status" className="px-3 py-2 text-sm">در حال دریافت…</p> : error ? <div role="alert" className="px-3 py-2 text-sm text-rose-700">{error}{onRetry ? <button type="button" className="btn-ghost mt-2" onClick={onRetry}>تلاش دوباره</button> : null}</div> : null}
          <ul id={listId} aria-busy={loading} role="listbox" aria-label={ariaLabel} className="min-h-0 overflow-y-auto text-sm">
            {loading || error ? null : visible.length === 0 ? (
              <li className="px-3 py-2 text-neutral-400">موردی پیدا نشد؛ عبارت دیگری را جستجو کنید.</li>
            ) : (
              visible.map((option, index) => (
                <li
                  key={option.value || "__empty"}
                  role="option"
                  aria-selected={option.value === value}
                  className={`cursor-pointer px-3 py-2 ${index === active ? "bg-selected" : ""} ${option.value === value ? "font-bold" : ""}`}
                  onMouseEnter={() => setActive(index)}
                  onClick={() => choose(option.value)}
                >
                  {option.label}
                </li>
              ))
            )}
          </ul>
          {pagination ? <div className="flex shrink-0 justify-between gap-2 border-t border-[color:var(--line)] p-2">
            <button type="button" className="btn-ghost text-xs" disabled={loading || !pagination.hasPrevious} onClick={pagination.onPrevious}>قبلی</button>
            <button type="button" className="btn-ghost text-xs" disabled={loading || !pagination.hasNext} onClick={pagination.onNext}>بعدی</button>
          </div> : null}
        </div>,
        triggerRef.current?.closest("dialog") ?? document.body,
      ) : null}
    </div>
  );
}
