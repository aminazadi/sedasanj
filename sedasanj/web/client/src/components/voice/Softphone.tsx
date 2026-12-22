import { useEffect, useRef, useState } from 'react';
import { Invitation, Web, type Session } from 'sip.js';
import { Icon } from '@iconify/react';
import closeIcon from '@iconify-icons/lucide/x';
import deleteIcon from '@iconify-icons/lucide/delete';
import headphonesIcon from '@iconify-icons/lucide/headphones';
import micIcon from '@iconify-icons/lucide/mic';
import micOffIcon from '@iconify-icons/lucide/mic-off';
import pauseIcon from '@iconify-icons/lucide/pause';
import phoneIcon from '@iconify-icons/lucide/phone';
import phoneIncomingIcon from '@iconify-icons/lucide/phone-incoming';
import phoneOffIcon from '@iconify-icons/lucide/phone-off';
import playIcon from '@iconify-icons/lucide/play';
import { ApiError, fmt, request } from '../../api';
import { createManager } from './sessionManager';
import { blockedDestination, dialNumber, labels, progress, rejection, tone, type Phase } from './phone';

type Credentials = {
  domain: string; username: string; password: string; emergency: string[];
};

type Connection = 'off' | 'connecting' | 'ready' | 'retry' | 'failed';
// Which step of the browser phone setup failed, so the message is actionable.
type Failure = 'api' | 'server' | 'register';

const status: Record<Connection, { label: string; dot: string }> = {
  off: { label: 'تلفن خاموش است', dot: 'bg-brand-on-dark/40' },
  connecting: { label: 'در حال اتصال…', dot: 'animate-pulse bg-[var(--color-warning)]' },
  ready: { label: 'تلفن متصل است', dot: 'bg-[var(--color-success)]' },
  retry: { label: 'اتصال مجدد…', dot: 'animate-pulse bg-[var(--color-warning)]' },
  failed: { label: 'اتصال ناموفق', dot: 'bg-[var(--color-danger)]' },
};

const livePhases: Phase[] = ['incoming', 'dialing', 'ringing', 'earlyMedia', 'answering'];
const badPhases: Phase[] = ['ended', 'busy', 'failed', 'unavailable', 'rejected'];

function failureMessage(step: Failure, code?: number): string {
  if (step === 'api') {
    if (code === 403) return 'تماس برای داخلی شما فعال نیست. از مدیر سازمان بخواهید تماس را فعال کند.';
    if (code === 503) return 'درگاه تماس آماده نیست. کمی بعد دوباره تلاش کنید یا با پشتیبانی تماس بگیرید.';
    return 'درخواست اتصال از پنل انجام نشد. اتصال اینترنت را بررسی و دوباره تلاش کنید.';
  }
  if (step === 'register') return 'ثبت‌نام تلفن در مرکز تلفن انجام نشد. از مدیر سازمان بخواهید وضعیت ترانک و داخلی را بررسی کند.';
  return 'اتصال به سرور تلفن برقرار نشد. دسترسی شبکه، مجوز میکروفن و فعال بودن تماس مرورگری را بررسی کنید.';
}

function phaseTone(value: Phase): string {
  if (value === 'connected') return 'text-[var(--color-success)]';
  if (value === 'held') return 'text-[var(--color-warning)]';
  return badPhases.includes(value) ? 'text-[var(--color-danger)]' : 'text-[var(--color-primary)]';
}

export default function Softphone({ target, close }: { target: { number: string }; close: () => void }) {
  const [number, setNumber] = useState(target.number);
  const [phase, setPhase] = useState<Phase>('idle');
  const [connection, setConnection] = useState<Connection>('off');
  const [failure, setFailure] = useState<Failure>('server');
  const [apiStatus, setApiStatus] = useState<number>();
  const [muted, setMuted] = useState(false);
  const [error, setError] = useState('');
  const audio = useRef<HTMLAudioElement>(null);
  const context = useRef<AudioContext>();
  const manager = useRef<ReturnType<typeof createManager>>();
  const session = useRef<Session>();
  const credentials = useRef<Credentials>();
  const generation = useRef(0);
  const ice = useRef<RTCIceServer[]>([]);
  const mediaAttempt = useRef(0);

  async function prepareMedia(attempt: number) {
    const servers = await request<RTCIceServer[]>('/v1/voice/ice', { method: 'POST' });
    if (!servers.length) throw new Error();
    if (attempt === mediaAttempt.current) ice.current = servers;
  }
  const active = ['incoming', 'answering', 'dialing', 'ringing', 'earlyMedia', 'connected', 'held', 'ending'].includes(phase);
  const answered = phase === 'connected' || phase === 'held';

  useEffect(() => {
    if (!active && !session.current) setNumber(target.number);
  }, [target]);
  useEffect(() => () => {
    generation.current++;
    mediaAttempt.current++;
    void manager.current?.disconnect().catch(() => undefined);
    void context.current?.close();
  }, []);
  useEffect(() => {
    const pattern = tone(phase);
    const device = context.current;
    if (!pattern || !device) return;
    const gain = device.createGain();
    gain.gain.value = 0.06;
    gain.connect(device.destination);
    let count = 0;
    let timer: number;
    function pulse() {
      if (!device || !pattern) return;
      const oscillator = device.createOscillator();
      oscillator.frequency.value = pattern.hz;
      oscillator.connect(gain);
      oscillator.start();
      oscillator.stop(device.currentTime + pattern.on);
      if (++count < pattern.count) timer = window.setTimeout(pulse, (pattern.on + pattern.off) * 1000);
    }
    pulse();
    return () => { clearTimeout(timer); gain.disconnect(); };
  }, [phase]);

  async function connect() {
    const id = ++generation.current;
    setConnection('connecting');
    setError('');
    setApiStatus(undefined);
    let step: Failure = 'api';
    try {
      context.current ??= new AudioContext();
      await context.current.resume();
      if (id !== generation.current) return;
      await manager.current?.disconnect();
      if (id !== generation.current) return;
      manager.current = undefined;
      credentials.current = undefined;
      const config = await request<Credentials>('/v1/voice/credentials', { method: 'POST' });
      if (id !== generation.current) return;
      if (!/^[a-z0-9.-]+\.sedasanj\.ir$/i.test(config.domain) || !/^[\w-]+$/.test(config.username) || !config.password || !Array.isArray(config.emergency)) throw new Error();
      credentials.current = config;
      const createHandler = Web.defaultSessionDescriptionHandlerFactory();
      const client = createManager(`wss://${config.domain}`, {
        aor: `sip:${config.username}@${config.domain}`, maxSimultaneousSessions: 1,
        reconnectionAttempts: 6, reconnectionDelay: 3, registrationRetry: true,
        sendDTMFUsingSessionDescriptionHandler: true,
        media: { constraints: { audio: true, video: false }, remote: { audio: audio.current! } },
        userAgentOptions: {
          authorizationUsername: config.username, authorizationPassword: config.password,
          logBuiltinEnabled: false, logConfiguration: false,
          sessionDescriptionHandlerFactory: call => createHandler(call, {
            peerConnectionConfiguration: { iceServers: ice.current },
          }),
        },
        delegate: {
          onRegistered() { if (id === generation.current) setConnection('ready'); },
          onUnregistered() { if (id === generation.current) setConnection('retry'); },
          onServerDisconnect() { if (id === generation.current) setConnection('retry'); },
          onCallCreated(call) {
            if (session.current || id !== generation.current) return;
            session.current = call;
            // SessionManager installs automatic REFER handling after onCallCreated.
            queueMicrotask(() => {
              if (call.delegate) call.delegate.onRefer = referral => { void referral.reject().catch(() => undefined); };
            });
            setMuted(false);
            setError('');
          },
          onCallReceived(call) {
            if (session.current !== call || id !== generation.current) {
              if (call instanceof Invitation) void call.reject({ statusCode: 486 }).catch(() => undefined);
              return;
            }
            mediaAttempt.current++;
            setNumber(call.remoteIdentity.uri.user ?? 'ناشناس');
            setPhase('incoming');
          },
          onCallAnswered(call) { if (session.current === call) setPhase('connected'); },
          onCallHold(call, held) { if (session.current === call) setPhase(held ? 'held' : 'connected'); },
          onCallHangup(call) {
            if (session.current !== call) return;
            session.current = undefined;
            setPhase(old => ['busy', 'failed', 'unavailable', 'rejected'].includes(old) ? old : 'ended');
          },
        },
      });
      manager.current = client;
      step = 'server';
      await client.phone.connect();
      if (id !== generation.current) return void client.disconnect().catch(() => undefined);
      step = 'register';
      await client.phone.register();
    } catch (error) {
      if (id !== generation.current) return;
      generation.current++;
      void manager.current?.disconnect().catch(() => undefined);
      setFailure(step);
      setApiStatus(error instanceof ApiError ? error.status : undefined);
      setConnection('failed');
    }
  }

  async function dial() {
    const config = credentials.current;
    const phone = manager.current?.phone;
    if (!config || !phone || session.current || connection !== 'ready') return;
    const destination = dialNumber(number);
    if (blockedDestination(destination, config.emergency)) {
      setError('شماره نامعتبر یا غیرمجاز است. برای تماس اضطراری از تلفن رومیزی استفاده کنید.');
      return;
    }
    const attempt = ++mediaAttempt.current;
    const current = () => attempt === mediaAttempt.current && manager.current?.phone === phone;
    setError('');
    setPhase('dialing');
    try {
      await prepareMedia(attempt);
      if (!current() || session.current) return;
      await phone.call(`sip:${destination}@${config.domain}`, { earlyMedia: true }, { requestDelegate: {
        onProgress: response => {
          if (current()) setPhase(old => progress(old, response.message.statusCode ?? 0, audio.current?.paused === false));
        },
        onReject: response => {
          if (current()) setPhase(rejection(response.message.statusCode ?? 0));
        },
      } });
    } catch {
      if (!current()) return;
      // SIP.js terminates the failed Inviter before rejecting call().
      setPhase('failed');
    }
  }

  async function action(kind: string) {
    const phone = manager.current?.phone;
    const call = session.current;
    if (kind === 'end') {
      mediaAttempt.current++;
      if (!call) setPhase('ended');
    }
    if (!phone || !call) return;
    const attempt = kind === 'answer' ? ++mediaAttempt.current : mediaAttempt.current;
    setError('');
    try {
      if (kind === 'answer') {
        setPhase('answering');
        await prepareMedia(attempt);
        if (attempt === mediaAttempt.current && session.current === call) await phone.answer(call);
      } else if (kind === 'end') {
        setPhase('ending');
        if (phase === 'incoming') await phone.decline(call);
        else await phone.hangup(call);
      } else if (kind === 'hold') await (phase === 'held' ? phone.unhold(call) : phone.hold(call));
      else if (kind === 'mute') {
        if (muted) phone.unmute(call); else phone.mute(call);
        setMuted(phone.isMuted(call));
      } else if (/^[0-9*#]$/.test(kind)) await phone.sendDTMF(call, kind);
    } catch {
      if (attempt !== mediaAttempt.current || session.current !== call) return;
      if (kind === 'answer' || kind === 'end') setPhase(phase);
      setError('عملیات انجام نشد؛ اتصال و مجوز میکروفون را بررسی و دوباره تلاش کنید.');
    }
  }

  const state = status[connection];
  return (
    <section dir="rtl" aria-label="تلفن سازمان" className="max-h-[calc(100dvh_-_3rem_-_env(safe-area-inset-bottom))] w-full max-w-xs overflow-x-hidden overflow-y-auto overscroll-contain rounded-2xl bg-canvas text-ink shadow-2xl ring-1 ring-[var(--color-primary)]/15 [scrollbar-width:thin]">
      <audio ref={audio} autoPlay className="hidden" onPlaying={() => setPhase(old => progress(old, 183, true))} />
      <header className="sticky top-0 z-10 flex items-center justify-between gap-3 bg-[var(--color-primary)] px-4 py-3 text-brand-on-dark">
        <div className="flex min-w-0 items-center gap-2.5">
          <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-brand-on-dark/15 text-lg"><Icon icon={phoneIcon} /></span>
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold leading-5">تلفن سازمان</p>
            <p className="flex items-center gap-1.5 text-[11px] leading-4 text-brand-on-dark/75">
              <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${state.dot}`} />
              {state.label}
            </p>
          </div>
        </div>
        {!active && (
          <button type="button" aria-label="بستن تلفن" onClick={close} className="grid h-8 w-8 shrink-0 place-items-center rounded-full text-brand-on-dark/80 transition hover:bg-brand-on-dark/15 hover:text-brand-on-dark focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-on-dark/60">
            <Icon icon={closeIcon} />
          </button>
        )}
      </header>

      <div className="grid gap-3 p-4">
        <div className="flex items-center gap-2 rounded-xl bg-[var(--color-primary)] px-3 py-2 text-brand-on-dark shadow-sm">
          <input
            className="min-w-0 flex-1 bg-transparent text-left text-2xl font-semibold tracking-[0.08em] text-brand-on-dark caret-brand-on-dark outline-none placeholder:font-normal placeholder:tracking-normal placeholder:text-brand-on-dark/50"
            dir="ltr" type="tel" inputMode="tel" placeholder="شماره مقصد"
            aria-label="شماره مقصد" value={number} readOnly={active}
            onChange={event => setNumber(fmt.latinDigits(event.target.value))}
          />
          {!active && number && (
            <button type="button" aria-label="پاک کردن آخرین رقم" onClick={() => setNumber(number.slice(0, -1))} className="grid h-8 w-8 shrink-0 place-items-center rounded-full text-brand-on-dark/80 transition hover:bg-brand-on-dark/15 hover:text-brand-on-dark focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-on-dark/60">
              <Icon icon={deleteIcon} />
            </button>
          )}
        </div>

        <p aria-live="polite" className={`flex min-h-5 items-center gap-2 text-xs font-medium ${phaseTone(phase)}`}>
          {livePhases.includes(phase) && <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-current" />}
          {labels[phase]}
        </p>

        {(!active || phase === 'connected') && (
          <div dir="ltr" className="grid grid-cols-3 gap-2">
            {Array.from('123456789*0#').map(key => (
              <button key={key} type="button" onPointerDown={event => event.preventDefault()} onClick={() => active ? action(key) : setNumber(number + key)} className="grid h-11 select-none place-items-center rounded-xl bg-[var(--color-primary)] text-lg font-semibold text-brand-on-dark shadow-sm transition hover:bg-[var(--color-primary-light)] active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]/40">
                {key}
              </button>
            ))}
          </div>
        )}

        {!active && connection === 'failed' && (
          <p role="alert" className="text-xs leading-5">{failureMessage(failure, apiStatus)}</p>
        )}
        {!active && connection !== 'ready' ? (
          <button type="button" disabled={connection === 'connecting'} onClick={connect} className="flex items-center justify-center gap-2 rounded-xl bg-[var(--color-primary)] px-4 py-2.5 text-sm font-semibold text-brand-on-dark shadow-sm transition hover:bg-[var(--color-primary-light)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]/40 disabled:cursor-not-allowed disabled:opacity-60">
            <Icon icon={headphonesIcon} /> {connection === 'connecting' ? 'در حال اتصال…' : 'فعال‌سازی صدا و اتصال'}
          </button>
        ) : phase === 'incoming' ? (
          <div className="flex gap-2">
            <button type="button" onClick={() => action('answer')} className="flex flex-1 items-center justify-center gap-2 rounded-xl bg-[var(--color-success)] px-3 py-2.5 text-sm font-semibold text-white transition hover:opacity-90">
              <Icon icon={phoneIncomingIcon} /> پاسخ
            </button>
            <button type="button" onClick={() => action('end')} className="flex flex-1 items-center justify-center gap-2 rounded-xl bg-[var(--color-danger)] px-3 py-2.5 text-sm font-semibold text-white transition hover:opacity-90">
              <Icon icon={phoneOffIcon} /> رد تماس
            </button>
          </div>
        ) : active ? (
          <div className="flex items-center gap-2">
            {answered && (
              <button type="button" aria-pressed={muted} onClick={() => action('mute')} className="flex flex-1 items-center justify-center gap-1.5 rounded-xl border border-accent/40 px-2 py-2.5 text-xs font-medium text-ink transition hover:bg-accent/10">
                <Icon icon={muted ? micOffIcon : micIcon} /> {muted ? 'وصل صدا' : 'بی‌صدا'}
              </button>
            )}
            {answered && (
              <button type="button" onClick={() => action('hold')} className="flex flex-1 items-center justify-center gap-1.5 rounded-xl border border-accent/40 px-2 py-2.5 text-xs font-medium text-ink transition hover:bg-accent/10">
                <Icon icon={phase === 'held' ? playIcon : pauseIcon} /> {phase === 'held' ? 'ادامه' : 'انتظار'}
              </button>
            )}
            <button type="button" disabled={phase === 'ending'} onClick={() => action('end')} className="flex flex-1 items-center justify-center gap-2 rounded-xl bg-[var(--color-danger)] px-3 py-2.5 text-sm font-semibold text-white transition hover:opacity-90 disabled:opacity-50">
              <Icon icon={phoneOffIcon} /> قطع
            </button>
          </div>
        ) : (
          <button type="button" disabled={!number || connection !== 'ready'} onClick={dial} className="flex items-center justify-center gap-2 rounded-xl bg-[var(--color-primary)] px-4 py-2.5 text-sm font-semibold text-brand-on-dark shadow-sm transition hover:bg-[var(--color-primary-light)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]/40 disabled:cursor-not-allowed disabled:opacity-50">
            <Icon icon={phoneIcon} /> تماس
          </button>
        )}

        {error && <p role="alert" className="rounded-lg border border-[var(--color-danger)] px-3 py-2 text-xs leading-5 text-[var(--color-danger)]">{error}</p>}
      </div>
    </section>
  );
}
