import { createContext, lazy, Suspense, useContext, useEffect, useState, type ReactNode } from 'react';
import { Icon } from '@iconify/react';
import phone from '@iconify-icons/lucide/phone';
import { request } from '../../api';
import { useAuth } from '../../auth';
import { dialNumber } from './phone';

const Softphone = lazy(() => import('./Softphone'));
const Dial = createContext<((number: string) => void) | null>(null);

export function VoiceProvider({ children }: { children: ReactNode }) {
  const { session } = useAuth();
  const owner = session ? `${session.tenantId}:${session.userId}` : '';
  const [access, setAccess] = useState<{ owner: string; ready: boolean }>();
  const [target, setTarget] = useState<{ owner: string; number: string }>();
  useEffect(() => {
    let active = true;
    setAccess(undefined);
    setTarget(undefined);
    if (owner) void request<{ enabled: boolean; ready: boolean }>('/v1/voice/status').then(status => {
      if (active && status.enabled) setAccess({ owner, ready: status.ready });
    }).catch(() => { if (active) setAccess(undefined); });
    return () => { active = false; };
  }, [owner]);
  const open = access?.owner === owner ? (number: string) => setTarget({ owner, number }) : null;
  return <Dial.Provider value={open}>
    {children}
    {open && (target?.owner !== owner ? <button type="button" className="btn-primary fixed bottom-20 left-4 z-40" onClick={() => open('')}>تلفن سازمان</button>
      : access?.ready ? <Suspense fallback={<div role="status">در حال بارگیری تلفن…</div>}>
        <Softphone key={owner} target={target} close={() => setTarget(undefined)} />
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
