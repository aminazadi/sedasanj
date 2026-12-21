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
    {open && (target?.owner !== owner ? <button type="button" className="btn-primary fixed bottom-20 left-4 z-40" onClick={() => open('')}>تلفن سازمان</button>
      : access?.ready ? <Suspense fallback={<div role="status">در حال بارگیری تلفن…</div>}>
        <Softphone key={`${owner}:${access.extension}`} target={target} close={() => setTarget(undefined)} />
      </Suspense> : <div role="status" className="fixed bottom-20 left-4 z-50 rounded-xl bg-white p-4 text-slate-900 shadow-xl">
        دروازهٔ تلفن آماده نیست؛ از مدیر سازمان پیگیری کنید.
        <button type="button" className="mr-3 underline" onClick={() => setTarget(undefined)}>بستن</button>
      </div>)}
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
