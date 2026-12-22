import { createContext, lazy, Suspense, useContext, useEffect, useState, type ReactNode } from 'react';
import { Icon } from '@iconify/react';
import phone from '@iconify-icons/lucide/phone';
import { ApiError, request } from '../../api';
import { watchBridge } from './bridge';
import { useAuth } from '../../auth';
import { dialNumber } from './phone';

type VoiceStatus = { enabled: boolean; ready: boolean; extension?: string | null };

const Softphone = lazy(() => import('./Softphone'));
const Dial = createContext<((number: string) => void) | null>(null);

export function VoiceProvider({ children }: { children: ReactNode }) {
  const { session } = useAuth();
  const owner = session?.role === 'operator' ? `${session.tenantId}:${session.userId}` : '';
  const [access, setAccess] = useState<VoiceStatus & { owner: string }>();
  const [target, setTarget] = useState<{ owner: string; number: string }>();
  useEffect(() => {
    setAccess(undefined);
    setTarget(undefined);
    if (!owner) return;
    return watchBridge<VoiceStatus>(async signal => {
      try {
        return await request<VoiceStatus>('/v1/voice/status', { signal });
      } catch (error) {
        if (error instanceof ApiError && [401, 403].includes(error.status)) return { enabled: false, ready: false };
        throw error;
      }
    }, status => {
      if (!status) return;
      if (!status.enabled) setTarget(undefined);
      setAccess(status.enabled ? { ...status, owner } : undefined);
    }, 15000, false);
  }, [owner]);
  const open = access?.owner === owner ? (number: string) => setTarget({ owner, number }) : null;
  return <Dial.Provider value={open}>
    {children}
    {open && <div dir="rtl" className="voice-dock pointer-events-none fixed inset-x-0 z-40 flex justify-center px-4 [&>*]:pointer-events-auto">
      {target?.owner !== owner ? (
        <button type="button" title="تماس با تلفن سازمان" onClick={() => open('')}
          className="voice-launcher inline-flex h-12 items-center justify-center gap-2 px-6 font-semibold shadow-lg ring-4 ring-canvas transition-transform hover:scale-105 active:scale-95 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-accent motion-reduce:transition-none">
          <Icon icon={phone} width={21} aria-hidden="true" />
          تماس
        </button>
      ) : access?.ready ? <Suspense fallback={<div role="status" className="rounded-xl bg-canvas p-4 text-ink shadow-xl">در حال بارگیری تلفن…</div>}>
        <Softphone key={`${owner}:${access.extension}`} target={target} close={() => setTarget(undefined)} />
      </Suspense> : <div className="flex max-w-sm items-center gap-3 rounded-2xl border border-accent/30 bg-canvas p-4 text-sm leading-6 text-ink shadow-xl">
        <span role="status">دروازهٔ تلفن آماده نیست؛ از مدیر سازمان پیگیری کنید.</span>
        <button type="button" className="p-2 underline underline-offset-4" onClick={() => setTarget(undefined)}>بستن</button>
      </div>}
    </div>}
  </Dial.Provider>;
}

export default function VoiceCallButton({ number }: { number?: string | null }) {
  const open = useContext(Dial);
  const value = dialNumber(number ?? '');
  if (!open || !value) return null;
  return <button type="button" aria-label={`تماس با ${value}`} title="تماس با تلفن سازمان" className="inline-flex items-center p-2 text-emerald-600" onClick={event => {
    event.stopPropagation();
    open(value);
  }}><Icon icon={phone} width={18} /></button>;
}
