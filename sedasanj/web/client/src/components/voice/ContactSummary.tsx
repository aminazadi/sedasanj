import { useEffect, useState } from 'react';
import { Icon } from '@iconify/react';
import sparklesIcon from '@iconify-icons/lucide/sparkles';
import { ApiError, request } from '../../api';

type Caller = { phone: string };
type Result = { caller: Caller; summary?: string; error?: string };

export function ContactSummary({ caller }: { caller: Caller }) {
  const [result, setResult] = useState<Result>();
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let current = true;
    if (caller.phone.replace(/\D/g, '').length < 3) return;
    void request<{ summary: string }>('/v1/contacts/summary', {
      method: 'POST', body: { phone: caller.phone },
    }).then(({ summary }) => {
      if (current) setResult({ caller, summary });
    }).catch((error: unknown) => {
      if (!current) return;
      const hidden = error instanceof ApiError && ([401, 403].includes(error.status)
        || ['contact_summary_disabled', 'invalid_phone'].includes(error.code));
      setResult(hidden ? { caller } : { caller, error: 'دریافت خلاصه ممکن نشد.' });
    });
    return () => { current = false; };
  }, [caller, attempt]);

  const ready = result?.caller === caller;
  if (caller.phone.replace(/\D/g, '').length < 3 || (ready && !result.summary && !result.error)) return null;
  return (
    <section aria-label="خلاصهٔ هوشمند مخاطب" aria-busy={!ready}
      className="mb-3 overflow-hidden border border-ink/15 bg-canvas text-ink">
      <div className="flex items-center gap-2 border-b border-ink/10 bg-ink/[0.045] px-3 py-2">
        <Icon icon={sparklesIcon} className="shrink-0 text-base text-[var(--color-primary)]" />
        <h3 className="text-xs font-medium">خلاصهٔ هوشمند مخاطب</h3>
        <span aria-hidden="true" className="ms-auto h-4 w-12 opacity-25"
          style={{ backgroundImage: 'repeating-linear-gradient(120deg, transparent 0 4px, currentColor 4px 5px)' }} />
      </div>
      <div aria-live="polite" className="max-h-[min(10rem,24dvh)] overflow-y-auto overscroll-contain px-3 py-2 text-xs leading-6 [overflow-wrap:anywhere] [scrollbar-width:thin]">
        {!ready ? (
          <div className="space-y-2 py-1 motion-safe:animate-pulse">
            <span className="sr-only">در حال بررسی سابقهٔ تماس‌ها</span>
            <div className="h-2 w-full bg-ink/15" />
            <div className="h-2 w-5/6 bg-ink/15" />
            <div className="h-2 w-3/5 bg-ink/15" />
          </div>
        ) : result.error ? (
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span>{result.error}</span>
            <button type="button" className="underline underline-offset-4"
              onClick={() => { setResult(undefined); setAttempt(value => value + 1); }}>تلاش دوباره</button>
          </div>
        ) : <p className="whitespace-pre-wrap">{result.summary}</p>}
      </div>
    </section>
  );
}
