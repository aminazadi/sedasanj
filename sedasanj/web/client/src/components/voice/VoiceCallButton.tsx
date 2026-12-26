import { createContext, useContext, useEffect, useState, type ComponentType, type ReactNode } from 'react';
import { Icon } from '@iconify/react';
import phone from '@iconify-icons/lucide/phone';
import { ApiError, request } from '../../api';
import { watchBridge } from './bridge';
import { useAuth } from '../../auth';
import { dialNumber } from './phone';

type VoiceStatus = {
  enabled: boolean; ready: boolean; extension?: string | null; reason?: string | null;
  registration_revision?: string | null;
  bridge_online?: boolean; gateway_routes_ready?: boolean; trunk_registered?: boolean;
};

function readinessMessage(reason?: string | null) {
  switch (reason) {
    case 'disabled': return 'تماس مرورگری در پلتفرم غیرفعال است. برای فعال‌سازی آزمایشی با پشتیبانی تماس بگیرید.';
    case 'bridge_offline': return 'ارتباط با مرکز تلفن قطع است. از مدیر سازمان بخواهید اتصال ماژول را بررسی کند.';
    case 'trunk_unregistered': return 'ثبت ترانک مرکز تلفن تأیید نشد. از مدیر سازمان بخواهید وضعیت ثبت ترانک را بررسی کند.';
    case 'routes_pending': return 'مسیر تماس داخلی آماده نیست. از مدیر سازمان بخواهید تنظیمات داخلی و مسیر تماس را بررسی کند.';
    case 'sync_pending': return 'همگام‌سازی داخلی تأیید نشد. کمی صبر کنید؛ اگر مشکل ادامه داشت، از مدیر سازمان بخواهید اتصال درگاه را بررسی کند.';
    case 'gateway_config': return 'تنظیمات درگاه تماس کامل نیست. از مدیر سازمان بخواهید با پشتیبانی تماس بگیرد.';
    case 'status_unavailable': return 'وضعیت تلفن در دسترس نیست. اتصال اینترنت را بررسی و دوباره تلاش کنید.';
    default: return 'درگاه تماس آماده نیست. از مدیر سازمان بخواهید وضعیت تلفن را بررسی کند.';
  }
}

type PhoneProps = { target: { number: string }; close: () => void; collapsed?: boolean; onIncoming?: () => void; lockKey: string; registrationRevision?: string | null; onActive: (active: boolean) => void };
// A failed chunk import must stay recoverable: Retry re-fetches instead of
// leaving an endless loading box (a fresh deploy can invalidate old chunks).
const loadPhone = () => import('./Softphone');

function VoicePhone(props: PhoneProps) {
  const [Phone, setPhone] = useState<ComponentType<PhoneProps> | null>(null);
  const [delayed, setDelayed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let live = true;
    const timer = window.setTimeout(() => { if (live) setDelayed(true); }, 20000);
    loadPhone().then(
      module => { if (live) setPhone(() => module.default); },
      () => { if (live) setDelayed(true); },
    ).finally(() => window.clearTimeout(timer));
    return () => { live = false; window.clearTimeout(timer); };
  }, [attempt]);
  if (Phone) return <Phone {...props} />;
  return <div role="status" className="rounded-xl bg-canvas p-4 text-ink shadow-xl">
    در حال بارگیری تلفن…
    {delayed && <button type="button" className="mt-2 block underline underline-offset-4" onClick={() => { setDelayed(false); setAttempt(value => value + 1); }}>
      بارگیری نشد؛ تلاش دوباره
    </button>}
  </div>;
}

const Dial = createContext<((number: string) => void) | null>(null);

export function VoiceProvider({ children }: { children: ReactNode }) {
  const { session } = useAuth();
  const owner = session?.role === 'operator' ? `${session.tenantId}:${session.userId}` : '';
  const [access, setAccess] = useState<VoiceStatus & { owner: string }>();
  const [activePhone, setActivePhone] = useState<string>();
  const [target, setTarget] = useState<{ owner: string; number: string }>();
  useEffect(() => {
    setAccess(undefined);
    setActivePhone(undefined);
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
      if (!status) {
        setAccess(previous => previous && !previous.ready ? { ...previous, reason: 'status_unavailable' } : previous);
        return;
      }
      if (!status.enabled || status.reason === 'disabled') setActivePhone(undefined);
      if (!status.enabled) setTarget(undefined);
      setAccess(status.enabled ? { ...status, owner } : undefined);
    }, 15000, false);
  }, [owner]);
  useEffect(() => {
    if (access?.ready) void loadPhone().catch(() => undefined);
  }, [access?.ready]);
  const phoneKey = `${owner}:${access?.extension}`;
  // A transient readiness poll must not tear down a live WebRTC session.
  const keepPhone = access?.ready || (activePhone === phoneKey && access?.reason !== 'disabled');
  const open = access?.owner === owner ? (number: string) => setTarget({ owner, number }) : null;
  return <Dial.Provider value={open}>
    {children}
    {access && access.owner === owner && <div dir="rtl" className="voice-dock pointer-events-none fixed inset-x-0 z-40 flex justify-start px-4 [&>*]:pointer-events-auto">
      {target?.owner !== owner && (
        <button type="button" aria-label="تماس با تلفن سازمان" title="تماس با تلفن سازمان" onClick={() => setTarget({ owner, number: '' })}
          className="voice-launcher inline-flex h-12 w-12 items-center justify-center shadow-lg ring-4 ring-canvas transition-transform hover:scale-105 active:scale-95 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-accent motion-reduce:transition-none">
          <Icon icon={phone} width={24} aria-hidden="true" />
        </button>
      )}
      {keepPhone && <VoicePhone key={phoneKey} onActive={active => setActivePhone(active ? phoneKey : undefined)} target={target ?? { number: '' }} lockKey={owner}
        registrationRevision={access.registration_revision}
        collapsed={target?.owner !== owner} onIncoming={() => setTarget({ owner, number: '' })}
        close={() => setTarget(undefined)} />}
      {target?.owner === owner && !keepPhone && <div className="flex max-w-sm items-center gap-3 rounded-2xl border border-accent/30 bg-canvas p-4 text-sm leading-6 text-ink shadow-xl">
        <span role="status">{readinessMessage(access?.reason)}</span>
        <button type="button" className="p-2 underline underline-offset-4" onClick={() => setTarget(undefined)}>بستن</button>
      </div>}
    </div>}
  </Dial.Provider>;
}

export default function VoiceCallButton({ number, className }: { number?: string | null; className?: string }) {
  const open = useContext(Dial);
  const value = dialNumber(number ?? '');
  if (!open || !value) return null;
  return <button type="button" aria-label={`تماس با ${value}`} title="تماس با تلفن سازمان" className={className ?? "inline-flex items-center p-2 text-emerald-600"} onClick={event => {
    event.stopPropagation();
    open(value);
  }}><Icon icon={phone} width={18} /></button>;
}
