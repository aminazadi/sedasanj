import { useEffect, useRef, useState } from 'react';
import { Invitation, Web, type Session } from 'sip.js';
import { Icon } from '@iconify/react';
import closeIcon from '@iconify-icons/lucide/x';
import deleteIcon from '@iconify-icons/lucide/delete';
import micIcon from '@iconify-icons/lucide/mic';
import micOffIcon from '@iconify-icons/lucide/mic-off';
import pauseIcon from '@iconify-icons/lucide/pause';
import phoneIcon from '@iconify-icons/lucide/phone';
import phoneIncomingIcon from '@iconify-icons/lucide/phone-incoming';
import sparklesIcon from '@iconify-icons/lucide/sparkles';
import phoneOffIcon from '@iconify-icons/lucide/phone-off';
import playIcon from '@iconify-icons/lucide/play';
import { ApiError, fmt, request } from '../../api';
import ProcessingIndicator from '../ProcessingIndicator';
import { acquireManagerLock, createManager } from './sessionManager';
import { blockedDestination, callTone, dialNumber, dialPlan, dialUri, dtmf, formatDuration, labels, progress, rejection, selectIceServers, tone, type Phase } from './phone';

type Credentials = {
  domain: string; extension?: string; username: string; password: string; emergency: string[];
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
const keyLetters: Record<string, string> = { '2': 'ABC', '3': 'DEF', '4': 'GHI', '5': 'JKL', '6': 'MNO', '7': 'PQRS', '8': 'TUV', '9': 'WXYZ', '0': '+' };
const keypad = Array.from('123456789*0#', key => ({ key, letters: keyLetters[key] }));

function failureMessage(step: Failure, code?: number): string {
  if (step === 'api') {
    if (code === 403) return 'تماس برای داخلی شما فعال نیست. از مدیر سازمان بخواهید تماس را فعال کند.';
    if (code === 503) return 'درگاه تماس آماده نیست. کمی بعد دوباره تلاش کنید یا با پشتیبانی تماس بگیرید.';
    return 'درخواست اتصال از پنل انجام نشد. اتصال اینترنت را بررسی و دوباره تلاش کنید.';
  }
  if (step === 'register') return 'ثبت‌نام تلفن انجام نشد. اگر تلفن در برگه یا دستگاه دیگری فعال است ابتدا آن را خاموش کنید؛ سپس وضعیت ترانک و داخلی را بررسی کنید.';
  return 'اتصال به سرور تلفن برقرار نشد. دسترسی شبکه، مجوز میکروفن و فعال بودن تماس مرورگری را بررسی کنید.';
}

function rejectionHint(code: number): string {
  if (code === 401 || code === 403) return 'سانترال اجازه این تماس را نداد؛ مجوز داخلی یا مسیر خروجی را بررسی کنید.';
  if (code === 404) return 'شماره مقصد در سانترال پیدا نشد.';
  if (code === 480 || code === 486) return 'مقصد در دسترس نیست؛ کمی بعد دوباره تلاش کنید.';
  if (code === 500 || code === 503) return 'مسیر تماس آماده نیست؛ وضعیت ترانک و ثبت آن را بررسی کنید.';
  return `تماس رد شد (کد ${code}).`;
}

function phaseTone(value: Phase): string {
  if (value === 'connected') return 'text-[var(--color-success)]';
  if (value === 'held') return 'text-[var(--color-warning)]';
  return badPhases.includes(value) ? 'text-[var(--color-danger)]' : 'text-[var(--color-primary)]';
}

type SoftphoneProps = {
  target: { number: string };
  close: () => void;
  collapsed?: boolean;
  onIncoming?: () => void;
  lockKey?: string;
};

export default function Softphone({ target, close, collapsed = false, onIncoming, lockKey = 'default' }: SoftphoneProps) {
  const [number, setNumber] = useState(target.number);
  const [phase, setPhase] = useState<Phase>('idle');
  const [connection, setConnection] = useState<Connection>('off');
  const [waitingLock, setWaitingLock] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [extension, setExtension] = useState('');
  const [failure, setFailure] = useState<Failure>('server');
  const [apiStatus, setApiStatus] = useState<number>();
  const [muted, setMuted] = useState(false);
  const [error, setError] = useState('');
  const [audioReady, setAudioReady] = useState(false);
  const [contactSummary, setContactSummary] = useState('');
  const [contactSummaryLoading, setContactSummaryLoading] = useState(false);
  const [contactSummaryError, setContactSummaryError] = useState('');
  const audio = useRef<HTMLAudioElement>(null);
  const context = useRef<AudioContext>();
  const collapsedRef = useRef(collapsed);
  const incomingRef = useRef(onIncoming);
  collapsedRef.current = collapsed;
  incomingRef.current = onIncoming;
  const manager = useRef<ReturnType<typeof createManager>>();
  const session = useRef<Session>();
  const credentials = useRef<Credentials>();
  const generation = useRef(0);
  const retryAttempt = useRef(0);
  const retryTimer = useRef(0);
  const ice = useRef<RTCIceServer[]>([]);
  const mediaAttempt = useRef(0);
  const phaseRef = useRef<Phase>(phase);
  phaseRef.current = phase;
  // Generation of the running local tone job: timers from an older job go quiet.
  const tones = useRef(0);
  const toneTimer = useRef(0);
  const [dialTones, setDialTones] = useState(false);

  // Key tones and ringback are synthesized locally, like a phone's own
  // keypad, so they are audible even before the network answers.
  function beep(device: AudioContext, frequencies: number[], seconds: number) {
    if (!frequencies.length) return;
    const start = device.currentTime;
    const gain = device.createGain();
    gain.gain.setValueAtTime(0, start);
    gain.gain.linearRampToValueAtTime(0.06, start + 0.004);
    gain.gain.setValueAtTime(0.06, start + Math.max(0.004, seconds - 0.01));
    gain.gain.linearRampToValueAtTime(0, start + seconds);
    gain.connect(device.destination);
    for (const hz of frequencies) {
      const oscillator = device.createOscillator();
      oscillator.frequency.value = hz;
      oscillator.connect(gain);
      oscillator.start(start);
      oscillator.stop(start + seconds);
    }
    window.setTimeout(() => gain.disconnect(), (seconds + 0.05) * 1000);
  }
  function stopTones() {
    tones.current++;
    window.clearTimeout(toneTimer.current);
  }
  function playKey(key: string) {
    const device = context.current;
    if (!device) return;
    void device.resume().catch(() => undefined).then(() => {
      if (device.state === 'running') beep(device, dtmf(key), 0.12);
    });
  }
  // After the call press, replay every entered digit once, then ringback.
  function playDialTones(digits: string) {
    const device = context.current;
    if (!device) return;
    void device.resume().catch(() => undefined).then(() => {
      // Redialing is allowed after a finished call; an active call is not.
      if (device.state !== 'running' || ['incoming', 'answering', 'connected', 'held', 'ending', 'earlyMedia'].includes(phaseRef.current)) return;
      stopTones();
      const id = tones.current;
      setDialTones(true);
      const { steps, ringAt } = dialPlan(digits);
      for (const step of steps) {
        window.setTimeout(() => { if (id === tones.current) beep(device, step.hz, step.on); }, step.at * 1000);
      }
      const pattern = tone('ringing');
      const ring = () => {
        if (id !== tones.current || !pattern) return;
        beep(device, [pattern.hz], pattern.on);
        toneTimer.current = window.setTimeout(ring, (pattern.on + pattern.off) * 1000);
      };
      toneTimer.current = window.setTimeout(ring, ringAt * 1000);
    });
  }

  async function prepareMedia(attempt: number) {
    const servers = await request<RTCIceServer[]>('/v1/voice/ice', { method: 'POST' });
    if (!servers.length) throw new Error();
    const selected = await selectIceServers(servers);
    if (attempt === mediaAttempt.current) ice.current = selected;
  }
  // Browsers start audio suspended until the user interacts with the page. The
  // first gesture resumes it so ring and call-progress tones are audible.
  function unlockAudio() {
    context.current ??= new AudioContext();
    const device = context.current;
    if (device.state !== 'suspended') { setAudioReady(true); return; }
    void device.resume().then(() => setAudioReady(device.state === 'running')).catch(() => undefined);
  }
  useEffect(() => {
    if (audioReady) return;
    // Keep listening until the context really runs: a gesture whose resume is
    // refused must not consume the only chance to unlock ring tones.
    const unlock = () => unlockAudio();
    window.addEventListener('pointerdown', unlock, true);
    window.addEventListener('keydown', unlock, true);
    return () => {
      window.removeEventListener('pointerdown', unlock, true);
      window.removeEventListener('keydown', unlock, true);
    };
  }, [audioReady]);
  useEffect(() => {
    if (phase === 'idle' || phase === 'ended' || phase === 'failed' || phase === 'rejected' || phase === 'busy' || phase === 'unavailable') {
      setContactSummary('');
      setContactSummaryError('');
      setContactSummaryLoading(false);
      return;
    }
    if (phase !== 'incoming' || !number) {
      return;
    }
    let cancelled = false;
    setContactSummary('');
    setContactSummaryError('');
    setContactSummaryLoading(true);
    void request<{ summary: string }>('/v1/contacts/summary', {
      method: 'POST',
      body: { phone: number },
    })
      .then((res) => {
        if (cancelled) return;
        setContactSummary(res.summary);
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setContactSummaryError(err instanceof Error ? err.message : 'خطا در تولید خلاصه');
      })
      .finally(() => {
        if (!cancelled) setContactSummaryLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [phase, number]);

  const active = ['incoming', 'answering', 'dialing', 'ringing', 'earlyMedia', 'connected', 'held', 'ending'].includes(phase);
  const answered = phase === 'connected' || phase === 'held';
  const [elapsed, setElapsed] = useState(0);

  // Talk time starts when the call is answered and keeps running through hold.
  useEffect(() => {
    if (!answered) {
      setElapsed(0);
      return;
    }
    const timer = window.setInterval(() => setElapsed(value => value + 1), 1000);
    return () => window.clearInterval(timer);
  }, [answered]);
  // Browsers may hold remote audio until the answer gesture; ask again once answered.
  useEffect(() => {
    if (answered) void audio.current?.play().catch(() => undefined);
  }, [answered]);

  useEffect(() => {
    if (!active && !session.current) setNumber(target.number);
  }, [target]);
  useEffect(() => () => {
    generation.current++;
    mediaAttempt.current++;
    stopTones();
    window.clearTimeout(retryTimer.current);
    void manager.current?.disconnect().catch(() => undefined);
    void context.current?.close();
  }, []);
  // A single tab owns registration. Waiting tabs automatically take over when
  // the owner closes, instead of replacing each other's sole PJSIP contact.
  useEffect(() => acquireManagerLock(lockKey, () => {
    setWaitingLock(false);
    activate();
  }, () => setWaitingLock(true)), [lockKey]);
  // Safety net: if the transport never recovers on its own, rebuild it.
  useEffect(() => {
    if (connection !== 'retry') return;
    const timer = window.setTimeout(() => {
      if (!manager.current) return;
      retryAttempt.current = 0;
      setAttempt(0);
      void connect(++generation.current);
    }, 30000);
    return () => window.clearTimeout(timer);
  }, [connection]);
  // The dial sequence owns the audio until the call leaves the waiting states.
  useEffect(() => {
    if (!dialTones) return;
    if (phase === 'dialing' || phase === 'ringing') return;
    stopTones();
    setDialTones(false);
  }, [phase, dialTones]);
  useEffect(() => {
    if (dialTones) return;
    // Early media can be silent or not connected yet (ICE), so the ringback
    // continues until the call is answered instead of leaving dead air.
    const pattern = callTone(phase);
    const device = context.current;
    if (!pattern || !device || !audioReady) return;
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
  }, [phase, audioReady, dialTones]);

  async function connect(id = ++generation.current) {
    if (id !== generation.current) return;
    window.clearTimeout(retryTimer.current);
    setConnection('connecting');
    setError('');
    setApiStatus(undefined);
    let step: Failure = 'api';
    try {
      // Audio needs a user gesture; connecting must not wait for it.
      unlockAudio();
      await manager.current?.disconnect();
      if (id !== generation.current) return;
      manager.current = undefined;
      credentials.current = undefined;
      const config = await request<Credentials>('/v1/voice/credentials', { method: 'POST' });
      if (id !== generation.current) return;
      if (!/^[a-z0-9.-]+\.sedasanj\.ir$/i.test(config.domain) || !/^[\w-]+$/.test(config.username) || !config.password || !Array.isArray(config.emergency)) throw new Error();
      credentials.current = config;
      setExtension(config.extension || config.username);
      // Preload ICE/TURN servers before any incoming call arrives: SIP.js creates
      // the peer connection (and captures iceServers) when the INVITE is received,
      // before prepareMedia() runs on answer, so incoming calls need them ready.
      // This must not block registration, so fetch in the background.
      void (async () => {
        try {
          const servers = await request<RTCIceServer[]>('/v1/voice/ice', { method: 'POST' });
          if (servers.length) ice.current = await selectIceServers(servers);
        } catch { /* keep any previously cached servers */ }
      })();
      const createHandler = Web.defaultSessionDescriptionHandlerFactory();
      const client = createManager(`wss://${config.domain}`, {
        aor: `sip:${config.username}@${config.domain}`, maxSimultaneousSessions: 1,
        reconnectionAttempts: 10, reconnectionDelay: 2, registrationRetry: true,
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
          onRegistered() {
            if (id !== generation.current) return;
            retryAttempt.current = 0;
            setAttempt(0);
            setConnection('ready');
          },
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
            // The ring must be audible: resume audio if the page already has
            // activation, and vibrate where the device supports it.
            unlockAudio();
            navigator.vibrate?.([400, 200, 400]);
            const rawNumber = call.remoteIdentity.uri.user ?? 'ناشناس';
            // Iranian mobile numbers sometimes arrive from the trunk without the
            // leading 0; restore it for display so the operator sees the full number.
            const normalized = /^9\d{9}$/.test(rawNumber) ? `0${rawNumber}` : rawNumber;
            setNumber(normalized);
            setPhase('incoming');
            if (collapsedRef.current) incomingRef.current?.();
          },
          onCallAnswered(call) { if (session.current === call) setPhase('connected'); },
          onCallHold(call, held) { if (session.current === call) setPhase(held ? 'held' : 'connected'); },
          onCallHangup(call) {
            if (session.current !== call) return;
            session.current = undefined;
            // A remote hangup before the answer carries no SIP code to show, so
            // name the likely cause instead of silently dropping to idle.
            if (['dialing', 'ringing', 'earlyMedia'].includes(phaseRef.current)) {
              setError('تماس پیش از پاسخ از سمت سانترال قطع شد؛ وضعیت ترانک و مسیر داخلی را بررسی کنید.');
            }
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
      void manager.current?.disconnect().catch(() => undefined);
      manager.current = undefined;
      credentials.current = undefined;
      setFailure(step);
      setApiStatus(error instanceof ApiError ? error.status : undefined);
      // Missing voice access is an account decision, not a transient fault.
      if (step === 'api' && error instanceof ApiError && error.status === 403) {
        setConnection('failed');
        return;
      }
      scheduleRetry(id);
    }
  }

  // Keep retrying with capped exponential backoff until the socket stabilizes.
  function scheduleRetry(id: number) {
    window.clearTimeout(retryTimer.current);
    const next = ++retryAttempt.current;
    setAttempt(next);
    setConnection('retry');
    const delay = Math.min(30, 2 ** Math.min(next, 4));
    retryTimer.current = window.setTimeout(() => { if (id === generation.current) void connect(id); }, delay * 1000);
  }

  function activate() {
    retryAttempt.current = 0;
    setAttempt(0);
    void connect(++generation.current);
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
    // Replay the entered digits, then the waiting ringback, like a phone.
    playDialTones(destination);
    try {
      await prepareMedia(attempt);
      if (!current() || session.current) return;
      await phone.call(dialUri(destination, config.domain), { earlyMedia: true }, { requestDelegate: {
        onProgress: response => {
          if (current()) setPhase(old => progress(old, response.message.statusCode ?? 0, audio.current?.paused === false));
        },
        onReject: response => {
          if (!current()) return;
          const code = response.message.statusCode ?? 0;
          setPhase(rejection(code));
          setError(rejectionHint(code));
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

  const state = waitingLock
    ? { label: 'تلفن در برگهٔ دیگری فعال است', dot: 'bg-[var(--color-warning)]' }
    : status[connection];
  // Stay mounted while collapsed so the SIP registration (and incoming calls) survive.
  const visible = !collapsed || active;
  return (
    <>
      <audio ref={audio} autoPlay className="hidden" onPlaying={() => setPhase(old => progress(old, 183, true))} />
      {visible && <section dir="rtl" aria-label="تلفن سازمان" className="voice-phone max-h-[calc(100dvh_-_3rem_-_env(safe-area-inset-bottom))] w-full max-w-xs overflow-x-hidden overflow-y-auto overscroll-contain rounded-2xl border border-ink/10 bg-canvas text-ink shadow-2xl [scrollbar-width:thin]">
      <header className="sticky top-0 z-10 flex items-center justify-between gap-3 bg-canvas/95 px-4 pb-1 pt-3 text-ink backdrop-blur">
        <div className="flex min-w-0 items-center gap-2">
          <p className="flex min-w-0 items-center gap-1.5 text-[11px] leading-4 text-ink-soft">
            <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${state.dot}`} />
            <span className="truncate">{state.label}{extension && connection !== 'off' ? ` · داخلی ${extension}` : ''}</span>
          </p>
        </div>
        {!active && (
          <button type="button" aria-label="بستن تلفن" onClick={close} className="grid h-8 w-8 shrink-0 place-items-center rounded-full text-ink-soft transition hover:bg-ink/5 hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]/40">
            <Icon icon={closeIcon} />
          </button>
        )}
      </header>

      <div className="grid gap-3 p-4">
        <div className="px-2 pt-1">
          <input
            className="w-full bg-transparent text-center text-3xl font-semibold tracking-[0.04em] text-ink caret-[var(--color-primary)] outline-none placeholder:text-base placeholder:font-normal placeholder:tracking-normal placeholder:text-ink-soft/50"
            dir="ltr" type="tel" inputMode="tel" placeholder="شماره مقصد"
            aria-label="شماره مقصد" value={number} readOnly={active}
            onChange={event => setNumber(fmt.latinDigits(event.target.value))}
          />
        </div>

        <p aria-live="polite" className={`flex min-h-5 items-center justify-center gap-2 text-xs font-medium ${phaseTone(phase)}`}>
          {livePhases.includes(phase) && <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-current" />}
          {labels[phase]}
          {answered && <span dir="ltr" aria-label="مدت مکالمه" className="tabular-nums">{formatDuration(elapsed)}</span>}
        </p>

        {(!active || answered) && (
          <div dir="ltr" className="grid w-full grid-cols-3 gap-2">
            {keypad.map(({ key, letters }) => (
              <button key={key} type="button" onPointerDown={event => event.preventDefault()} onClick={() => { playKey(key); if (active) void action(key); else setNumber(number + key); }} className="voice-key flex h-14 w-full select-none flex-col items-center justify-center rounded-2xl bg-ink/[0.06] leading-none text-ink transition hover:bg-ink/10 active:scale-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]/40">
                <span className="text-lg font-medium">{key}</span>
                {letters && <span className="mt-0.5 text-[8px] font-semibold tracking-[0.1em] text-ink-soft">{letters}</span>}
              </button>
            ))}
          </div>
        )}

        {!active && waitingLock && (
          <p role="status" className="text-xs leading-5">برای جلوگیری از قطع ثبت تلفن، فقط یک برگه در این مرورگر مالک تماس است. با بستن برگهٔ مالک، این برگه به‌طور خودکار وصل می‌شود.</p>
        )}
        {!active && !waitingLock && (connection === 'failed' || connection === 'retry') && (
          <p role="alert" className="text-xs leading-5">{failureMessage(failure, apiStatus)}</p>
        )}
        {!active && connection === 'retry' && (
          <p className="text-center text-[11px] leading-4 text-ink-soft">تلاش خودکار {attempt} در جریان است؛ اتصال را دوباره برقرار می‌کنم.</p>
        )}
        {phase === 'incoming' ? (
          <div className="space-y-3 py-1">
            {(contactSummaryLoading || contactSummary || contactSummaryError) && (
              <div className="overflow-hidden rounded-2xl border border-[var(--color-primary)]/15 bg-gradient-to-br from-white to-[var(--color-primary)]/5 shadow-sm">
                <div className="flex items-center gap-2 border-b border-[var(--color-primary)]/10 px-3 py-2">
                  <span className="grid h-7 w-7 place-items-center rounded-full bg-[var(--color-primary)]/10 text-[var(--color-primary)]">
                    <Icon icon={sparklesIcon} className="text-sm" />
                  </span>
                  <div className="min-w-0">
                    <p className="text-xs font-bold text-ink">خلاصهٔ هوشمند مخاطب</p>
                    <p className="text-[10px] leading-4 text-ink-soft">بر پایهٔ تاریخچهٔ تماس‌ها</p>
                  </div>
                </div>
                <div className="max-h-44 overflow-y-auto px-3 py-2 text-xs leading-6 text-slate-700">
                  {contactSummaryLoading && (
                    <div className="space-y-2" aria-live="polite">
                      <div className="h-3 w-5/6 animate-pulse rounded bg-slate-200" />
                      <div className="h-3 w-4/6 animate-pulse rounded bg-slate-200" />
                      <div className="h-3 w-3/6 animate-pulse rounded bg-slate-200" />
                    </div>
                  )}
                  {contactSummaryError && <p className="text-red-600">{contactSummaryError}</p>}
                  {contactSummary && <p className="whitespace-pre-wrap">{contactSummary}</p>}
                </div>
              </div>
            )}
            <div className="flex items-center justify-center gap-4">
            <button type="button" onClick={() => action('answer')} aria-label="پاسخ" className="grid h-14 w-14 place-items-center rounded-full bg-[var(--color-success)] text-xl text-white shadow-md transition hover:opacity-90 active:scale-95">
              <Icon icon={phoneIncomingIcon} />
            </button>
            <button type="button" onClick={() => action('end')} aria-label="رد تماس" className="grid h-14 w-14 place-items-center rounded-full bg-[var(--color-danger)] text-xl text-white shadow-md transition hover:opacity-90 active:scale-95">
              <Icon icon={phoneOffIcon} />
            </button>
          </div>
        </div>
        ) : active ? (
          <div className="space-y-3 py-1">
            {(contactSummary || contactSummaryLoading || contactSummaryError) && (
              <div className="overflow-hidden rounded-2xl border border-[var(--color-primary)]/15 bg-gradient-to-br from-white to-[var(--color-primary)]/5 shadow-sm">
                <div className="flex items-center gap-2 border-b border-[var(--color-primary)]/10 px-3 py-2">
                  <span className="grid h-7 w-7 place-items-center rounded-full bg-[var(--color-primary)]/10 text-[var(--color-primary)]">
                    <Icon icon={sparklesIcon} className="text-sm" />
                  </span>
                  <div className="min-w-0">
                    <p className="text-xs font-bold text-ink">خلاصهٔ هوشمند مخاطب</p>
                    <p className="text-[10px] leading-4 text-ink-soft">در طول مکالمه در دسترس است</p>
                  </div>
                </div>
                <div className="max-h-36 overflow-y-auto px-3 py-2 text-xs leading-6 text-slate-700">
                  {contactSummaryLoading && (
                    <div className="space-y-2" aria-live="polite">
                      <div className="h-3 w-5/6 animate-pulse rounded bg-slate-200" />
                      <div className="h-3 w-4/6 animate-pulse rounded bg-slate-200" />
                    </div>
                  )}
                  {contactSummaryError && <p className="text-red-600">{contactSummaryError}</p>}
                  {contactSummary && <p className="whitespace-pre-wrap">{contactSummary}</p>}
                </div>
              </div>
            )}
            <div className="flex items-center justify-center gap-3 py-1">
            {answered && (
              <button type="button" aria-pressed={muted} onClick={() => action('mute')} className="flex h-12 w-12 flex-col items-center justify-center gap-0.5 rounded-full bg-ink/[0.06] text-ink transition hover:bg-ink/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]/40">
                <Icon icon={muted ? micOffIcon : micIcon} className="text-lg" />
                <span className="text-[9px]">{muted ? 'وصل صدا' : 'بی‌صدا'}</span>
              </button>
            )}
            {answered && (
              <button type="button" onClick={() => action('hold')} className="flex h-12 w-12 flex-col items-center justify-center gap-0.5 rounded-full bg-ink/[0.06] text-ink transition hover:bg-ink/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]/40">
                <Icon icon={phase === 'held' ? playIcon : pauseIcon} className="text-lg" />
                <span className="text-[9px]">{phase === 'held' ? 'ادامه' : 'انتظار'}</span>
              </button>
            )}
            <button type="button" disabled={phase === 'ending'} onClick={() => action('end')} aria-label="قطع تماس" className="grid h-14 w-14 place-items-center rounded-full bg-[var(--color-danger)] text-xl text-white shadow-md transition hover:opacity-90 active:scale-95 disabled:opacity-50">
              <Icon icon={phoneOffIcon} />
            </button>
          </div>
          </div>
        ) : (
          <div className="grid w-full grid-cols-3 items-center justify-items-center gap-2 py-1">
            <span aria-hidden className="h-10 w-10" />
            <button
              type="button"
              aria-label={waitingLock ? 'در انتظار آزاد شدن تلفن' : connection === 'ready' ? 'تماس' : 'تلاش دوباره برای اتصال'}
              disabled={waitingLock || (connection === 'ready' ? !number : connection === 'connecting')}
              onClick={connection === 'ready' ? dial : activate}
              className={`grid h-14 w-14 justify-self-center place-items-center overflow-hidden rounded-full text-2xl text-white shadow-md transition hover:opacity-90 active:scale-95 focus-visible:outline-none focus-visible:ring-2 disabled:cursor-not-allowed disabled:opacity-40 ${connection === 'ready' ? 'bg-[var(--color-success)] focus-visible:ring-[var(--color-success)]/40' : 'bg-[var(--color-primary)]/10 ring-1 ring-[var(--color-primary)]/20 focus-visible:ring-[var(--color-primary)]/40'}`}
            >
              {connection === 'ready'
                ? <Icon icon={phoneIcon} />
                : <ProcessingIndicator size="md" label="در حال اتصال به سرور تلفن" />}
            </button>
            {number ? (
              <button type="button" aria-label="پاک کردن آخرین رقم" onClick={() => setNumber(number.slice(0, -1))} className="grid h-10 w-10 justify-self-center place-items-center rounded-full text-ink-soft transition hover:bg-ink/5 hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--color-primary)]/40">
                <Icon icon={deleteIcon} />
              </button>
            ) : <span aria-hidden className="h-10 w-10" />}
          </div>
        )}

        {error && <p role="alert" className="rounded-lg border border-[var(--color-danger)] px-3 py-2 text-xs leading-5 text-[var(--color-danger)]">{error}</p>}
      </div>
      </section>}
    </>
  );
}
