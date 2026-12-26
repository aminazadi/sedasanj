import { useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import VoiceContacts from './VoiceContacts';
import { Invitation, type Web, type Session } from 'sip.js';
import { Icon } from '@iconify/react';
import closeIcon from '@iconify-icons/lucide/x';
import deleteIcon from '@iconify-icons/lucide/delete';
import micIcon from '@iconify-icons/lucide/mic';
import micOffIcon from '@iconify-icons/lucide/mic-off';
import pauseIcon from '@iconify-icons/lucide/pause';
import phoneIcon from '@iconify-icons/lucide/phone';
import phoneIncomingIcon from '@iconify-icons/lucide/phone-incoming';
import { enableNotifications, notificationPermission, notifyCaller, requestOnPanelLoad } from './incomingNotification';
import { ContactSummary } from './ContactSummary';
import phoneOffIcon from '@iconify-icons/lucide/phone-off';
import playIcon from '@iconify-icons/lucide/play';
import { ApiError, fmt, request } from '../../api';
import ProcessingIndicator from '../ProcessingIndicator';
import { acquireManagerLock, createManager } from './sessionManager';
import { audioPackets, createMedia, iceLease, mediaHint } from './media';
import { blockedDestination, callTone, dialNumber, dialPlan, dialUri, dtmf, formatDuration, labels, progress, rejection, tone, type Phase } from './phone';

type Credentials = {
  domain: string; relay_only?: boolean; extension?: string; username: string; password: string; emergency: string[];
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

const registrationExpires = 120;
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
  if (step === 'register') return 'ثبت داخلی انجام نشد. وضعیت ترانک و تعداد دستگاه‌های ثبت‌شده را بررسی کنید.';
  return 'اتصال به سرور تلفن برقرار نشد. دسترسی شبکه و فعال بودن تماس مرورگری را بررسی کنید.';
}

function rejectionHint(code: number): string {
  if (code === 401 || code === 403) return 'سانترال اجازه این تماس را نداد؛ مجوز داخلی یا مسیر خروجی را بررسی کنید.';
  if (code === 404) return 'شماره مقصد در سانترال پیدا نشد. شماره را بررسی کنید.';
  if (code === 480 || code === 486) return 'مقصد در دسترس نیست؛ کمی بعد دوباره تلاش کنید.';
  if (code === 500 || code === 503) return 'مسیر تماس آماده نیست؛ وضعیت ترانک و ثبت آن را بررسی کنید.';
  return `تماس برقرار نشد (کد ${code}). دوباره تلاش کنید و در صورت تکرار، کد را به پشتیبانی بدهید.`;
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
  onActive?: (active: boolean) => void;
  lockKey?: string;
  registrationRevision?: string | null;
};

export default function Softphone({ target, close, collapsed = false, onIncoming, onActive, registrationRevision, lockKey = 'default' }: SoftphoneProps) {
  const [number, setNumber] = useState(target.number);
  const [searchParams, setSearchParams] = useSearchParams();
  const contactsTab = searchParams.get('voice_tab') === 'contacts';
  function setContactsTab(contacts: boolean) {
    const next = new URLSearchParams(searchParams);
    if (contacts) next.set('voice_tab', 'contacts'); else next.delete('voice_tab');
    setSearchParams(next, { replace: true });
  }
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
  const [caller, setCaller] = useState<{ phone: string }>();
  const [permission, setPermission] = useState(notificationPermission);
  const answerButton = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    let mounted = true;
    const refresh = () => setPermission(notificationPermission());
    void requestOnPanelLoad().then(() => { if (mounted) refresh(); });
    window.addEventListener('focus', refresh);
    return () => { mounted = false; window.removeEventListener('focus', refresh); };
  }, []);
  useEffect(() => {
    if (phase !== 'incoming' || !caller || permission !== 'granted') return;
    return notifyCaller(caller.phone, signal => request<{ name: string | null }>('/v1/contacts/caller-name', {
      method: 'POST', body: { phone: caller.phone }, signal,
    }), () => {
      if (collapsedRef.current) incomingRef.current?.();
      answerButton.current?.focus();
    }, () => setPermission('unsupported'));
  }, [phase, caller, permission]);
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
  const latestRevision = useRef(registrationRevision);
  const connectingRevision = useRef(registrationRevision);
  latestRevision.current = registrationRevision;
  const retryAttempt = useRef(0);
  const retryTimer = useRef(0);
  const lease = useRef<ReturnType<typeof iceLease>>();
  lease.current ??= iceLease(signal => request<RTCIceServer[]>('/v1/voice/ice', { method: 'POST', signal }));
  const ice = useRef<RTCIceServer[]>([]);
  const handler = useRef<Web.SessionDescriptionHandler>();
  const ending = useRef(false);
  const setupTimer = useRef(0);
  const failedMedia = useRef(false);
  const endTimer = useRef(0);
  const registrationTimer = useRef(0);
  const [blockedAudio, setBlockedAudio] = useState(false);
  const [packetWarning, setPacketWarning] = useState('');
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
    const attempt = mediaAttempt.current;
    void device.resume().catch(() => undefined).then(() => {
      if (attempt !== mediaAttempt.current) return;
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

  function releaseCall() {
    window.clearTimeout(setupTimer.current);
    window.clearTimeout(endTimer.current);
    session.current = undefined;
    ending.current = false;
    ice.current = [];
    handler.current?.close();
    handler.current = undefined;
    if (audio.current) {
      audio.current.pause();
      audio.current.srcObject = null;
    }
    stopTones();
    setDialTones(false);
    setBlockedAudio(false);
    setPacketWarning('');
  }

  function endCall(failed = false, hint = mediaHint) {
    if (ending.current) return;
    const call = session.current;
    const client = manager.current;
    mediaAttempt.current++;
    if (failed) {
      lease.current!.reset();
      setError(hint);
    }
    if (!call || !client) {
      releaseCall();
      setPhase(failed ? 'failed' : 'ended');
      return;
    }
    ending.current = true;
    failedMedia.current = failed;
    setPhase('ending');
    const recover = () => {
      if (session.current !== call || manager.current !== client) return;
      releaseCall();
      setPhase('failed');
      void connect(++generation.current);
      setError(hint);
    };
    endTimer.current = window.setTimeout(recover, 3000);
    const stop = phaseRef.current === 'incoming' ? client.phone.decline(call) : client.phone.hangup(call);
    void stop.catch(recover);
  }

  async function playRemote() {
    const element = audio.current;
    const call = session.current;
    if (!call || !element?.srcObject) return;
    try {
      await element.play();
      if (session.current === call) setBlockedAudio(false);
    } catch {
      if (session.current === call && element.paused) setBlockedAudio(true);
    }
  }

  // Browsers start audio suspended until the user interacts with the page. The
  // first gesture resumes it so ring and call-progress tones are audible.
  function unlockAudio() {
    if (typeof AudioContext === 'undefined') return;
    try {
      if (!context.current || context.current.state === 'closed') context.current = new AudioContext();
    } catch {
      // Local tones are optional. A device limit must not interrupt signaling.
      return;
    }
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
  const active = ['incoming', 'answering', 'dialing', 'ringing', 'earlyMedia', 'connected', 'held', 'ending'].includes(phase);
  useEffect(() => { onActive?.(active); }, [active]);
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
  // The account can rotate between two successful readiness polls without the
  // extension changing. Keep the tab lock and wait for any active call to end.
  useEffect(() => {
    if (!registrationRevision || registrationRevision === connectingRevision.current ||
        active || session.current || waitingLock || connection === 'off') return;
    activate();
  }, [registrationRevision, active, waitingLock, connection]);

  useEffect(() => {
    if (connection !== 'ready') return;
    let lastTick = Date.now();
    function check(event?: Event) {
      const client = manager.current;
      if (!client) return;
      const now = Date.now();
      const suspended = now - lastTick >= registrationExpires * 1000;
      lastTick = now;
      // An open WebSocket can outlive its NAT binding or a suspended tab's
      // registration. Never restart signaling in the middle of a call.
      const resumed = event?.type === 'pageshow' && (event as PageTransitionEvent).persisted;
      if ((suspended || resumed || event?.type === 'online' || !client.phone.isConnected()) &&
          !session.current && !livePhases.includes(phaseRef.current)) {
        activate();
        return;
      }
      lease.current!.warm();
    }
    const timer = window.setInterval(check, 60000);
    window.addEventListener('online', check);
    window.addEventListener('pageshow', check);
    document.addEventListener('visibilitychange', check);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener('online', check);
      window.removeEventListener('pageshow', check);
      document.removeEventListener('visibilitychange', check);
    };
  }, [connection]);

  useEffect(() => {
    if (!livePhases.includes(phase)) return;
    const call = session.current;
    const attempt = mediaAttempt.current;
    const timeout = phase === 'answering' ? 25000 : phase === 'incoming' ? 50000 : 80000;
    const timer = window.setTimeout(() => {
      if (attempt === mediaAttempt.current && (!call || call === session.current) && phaseRef.current === phase) endCall(true);
    }, timeout);
    return () => window.clearTimeout(timer);
  }, [phase]);

  useEffect(() => {
    if (phase !== 'connected') return;
    void playRemote();
    const pc = handler.current?.peerConnection;
    if (!pc) return;
    let live = true;
    let previous = { sent: 0, received: 0 };
    let missed = 0;
    const timer = window.setInterval(async () => {
      const now = await audioPackets(pc).catch(() => undefined);
      if (!live || !now || pc !== handler.current?.peerConnection) return;
      const incoming = now.received > previous.received;
      const outgoing = muted || now.sent > previous.sent;
      previous = now;
      missed = incoming && outgoing ? 0 : missed + 1;
      setPacketWarning(missed < 2 ? '' : (incoming ? 'ارسال صدا متوقف است. ' : 'بستهٔ صوتی دریافت نمی‌شود. ') + mediaHint);
      if (missed >= 3 && !now.received && !now.sent && !muted && pc.connectionState !== 'connected') endCall(true);
    }, 5000);
    return () => { live = false; window.clearInterval(timer); setPacketWarning(''); };
  }, [phase, muted]);

  useEffect(() => {
    if (!active && !session.current) setNumber(target.number);
  }, [target]);
  useEffect(() => () => {
    generation.current++;
    mediaAttempt.current++;
    lease.current?.reset();
    window.clearTimeout(registrationTimer.current);
    releaseCall();
    window.clearTimeout(retryTimer.current);
    void manager.current?.disconnect().catch(() => undefined);
    void context.current?.close();
    context.current = undefined;
  }, []);
  // A single tab owns registration. Waiting tabs automatically take over when
  // the owner closes, instead of replacing each other's sole PJSIP contact.
  useEffect(() => acquireManagerLock(lockKey, () => {
    setWaitingLock(false);
    activate();
  }, () => setWaitingLock(true)), [lockKey]);
  // Safety net: if the transport never recovers on its own, rebuild it.
  useEffect(() => {
    if (connection !== 'retry' || active) return;
    const timer = window.setTimeout(() => {
      if (!manager.current) return;
      retryAttempt.current = 0;
      setAttempt(0);
      void connect(++generation.current);
    }, 10000);
    return () => window.clearTimeout(timer);
  }, [connection, active]);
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
    connectingRevision.current = latestRevision.current;
    setConnection('connecting');
    setError('');
    setApiStatus(undefined);
    let step: Failure = 'api';
    try {
      // Audio needs a user gesture; connecting must not wait for it.
      unlockAudio();
      const old = manager.current;
      manager.current = undefined;
      credentials.current = undefined;
      lease.current!.reset();
      window.clearTimeout(registrationTimer.current);
      registrationTimer.current = window.setTimeout(() => {
        if (generation.current === id) {
          setFailure(step);
          scheduleRetry(++generation.current);
        }
      }, 15000);
      if (old) {
        const force = window.setTimeout(() => {
          void old.phone.userAgent.transport.disconnect().catch(() => undefined);
        }, 1200);
        await Promise.race([
          old.disconnect().catch(() => undefined),
          new Promise(resolve => window.setTimeout(resolve, 1500)),
        ]);
        window.clearTimeout(force);
      }
      if (id !== generation.current) return;
      const config = await request<Credentials>('/v1/voice/credentials', { method: 'POST' });
      if (id !== generation.current) return;
      if (!/^[a-z0-9.-]+\.sedasanj\.ir$/i.test(config.domain) || !/^[\w-]+$/.test(config.username) || !config.password || !Array.isArray(config.emergency)) throw new Error();
      credentials.current = config;
      setExtension(config.extension || config.username);

      const client = createManager(`wss://${config.domain}`, {
        aor: `sip:${config.username}@${config.domain}`, maxSimultaneousSessions: 1,
        registererOptions: { expires: registrationExpires, refreshFrequency: 50, logConfiguration: false },
        reconnectionAttempts: 10, reconnectionDelay: 2, registrationRetry: true,
        sendDTMFUsingSessionDescriptionHandler: true,
        media: { constraints: { audio: true, video: false }, remote: call => session.current === call && id === generation.current ? { audio: audio.current! } : {} },
        userAgentOptions: {
          authorizationUsername: config.username, authorizationPassword: config.password,
          logBuiltinEnabled: false, logConfiguration: false,
          sessionDescriptionHandlerFactory: call => {
            const current = () => id === generation.current && session.current === call && !ending.current;
            if (!current() || !ice.current.length) throw new Error(mediaHint);
            return handler.current = createMedia(call, ice.current, !!config.relay_only, current, hint => {
              if (current()) endCall(true, hint);
            });
          },
        },
        delegate: {
          onRegistered() {
            if (id !== generation.current) return;
            window.clearTimeout(registrationTimer.current);
            lease.current!.warm();
            retryAttempt.current = 0;
            setAttempt(0);
            setConnection('ready');
          },
          onUnregistered() { if (id === generation.current) setConnection('retry'); },
          onServerDisconnect() {
            if (id !== generation.current) return;
            if (session.current || livePhases.includes(phaseRef.current)) {
              mediaAttempt.current++;
              releaseCall();
              setPhase('failed');
              setError(mediaHint);
            }
            lease.current!.reset();
            setConnection('retry');
          },
          onCallCreated(call) {
            if (session.current || id !== generation.current) return;
            session.current = call;
            failedMedia.current = false;
            // SessionManager installs automatic REFER handling after onCallCreated.
            queueMicrotask(() => {
              if (call.delegate) call.delegate.onRefer = referral => { void referral.reject().catch(() => undefined); };
            });
            setCaller(undefined);
            setMuted(false);
            setError('');
          },
          onCallReceived(call) {
            if (session.current !== call || id !== generation.current) {
              if (call instanceof Invitation) void call.reject({ statusCode: 486 }).catch(() => undefined);
              return;
            }
            mediaAttempt.current++;
            lease.current!.warm();
            // The ring must be audible: resume audio if the page already has
            // activation, and vibrate where the device supports it.
            unlockAudio();
            navigator.vibrate?.([400, 200, 400]);
            const rawNumber = call.remoteIdentity.uri.user ?? 'ناشناس';
            // Iranian mobile numbers sometimes arrive from the trunk without the
            // leading 0; restore it for display so the operator sees the full number.
            const normalized = /^9\d{9}$/.test(rawNumber) ? `0${rawNumber}` : rawNumber;
            setNumber(normalized);
            setCaller({ phone: normalized });
            setPhase('incoming');
            if (collapsedRef.current) incomingRef.current?.();
          },
          onCallAnswered(call) {
            if (session.current !== call || ending.current) return;
            window.clearTimeout(setupTimer.current);
            setPhase('connected');
          },
          onCallHold(call, held) { if (session.current === call && !ending.current) setPhase(held ? 'held' : 'connected'); },
          onCallHangup(call) {
            if (session.current !== call || id !== generation.current) return;
            const local = ending.current;
            releaseCall();
            // Keep a specific SIP rejection if it arrived before the terminal state.
            if (!local && ['dialing', 'ringing', 'earlyMedia'].includes(phaseRef.current)) {
              setError(reason => reason || 'تماس پیش از پاسخ قطع شد. وضعیت ترانک و مسیر داخلی را بررسی کنید.');
            }
            if (failedMedia.current) return setPhase('failed');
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
      window.clearTimeout(registrationTimer.current);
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
      scheduleRetry(generation.current);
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
      const servers = await lease.current!.get();
      if (!current() || session.current) return;
      if (!phone.isConnected()) {
        endCall();
        activate();
        setError('ارتباط تلفن قطع شده بود. پس از اتصال دوباره شماره‌گیری کنید.');
        return;
      }
      ice.current = servers;
      setupTimer.current = window.setTimeout(() => {
        if (current() && session.current) endCall(true);
      }, 25000);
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
      if (current()) window.clearTimeout(setupTimer.current);
    } catch {
      if (!current()) return;
      endCall(true);
    }
  }

  async function action(kind: string) {
    const phone = manager.current?.phone;
    const call = session.current;
    if (kind === 'end') { setError(''); return endCall(); }
    if (!phone || !call || ending.current) return;
    const attempt = kind === 'answer' ? ++mediaAttempt.current : mediaAttempt.current;
    setError('');
    try {
      if (kind === 'answer') {
        setPhase('answering');
        const servers = await lease.current!.get();
        if (attempt !== mediaAttempt.current || session.current !== call) return;
        ice.current = servers;
        await phone.answer(call);
      } else if (kind === 'hold') await (phase === 'held' ? phone.unhold(call) : phone.hold(call));
      else if (kind === 'mute') {
        if (muted) phone.unmute(call); else phone.mute(call);
        setMuted(phone.isMuted(call));
      } else if (/^[0-9*#]$/.test(kind)) await phone.sendDTMF(call, kind);
    } catch {
      if (attempt !== mediaAttempt.current) return;
      if (kind === 'answer' && (!session.current || session.current === call)) return endCall(true);
      if (session.current !== call) return;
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
        {!active && <div role="tablist" aria-label="بخش‌های تلفن" className="grid grid-cols-2 border-b border-ink/10">
          <button type="button" role="tab" id="voice-dial-tab" aria-controls="voice-dial-panel" aria-selected={!contactsTab} onClick={() => setContactsTab(false)} className={`border-b-2 py-2 text-sm ${!contactsTab ? 'border-[var(--color-primary)] text-[var(--color-primary)]' : 'border-transparent text-ink-soft'}`}>شماره‌گیری</button>
          <button type="button" role="tab" id="voice-contacts-tab" aria-controls="voice-contacts-panel" aria-selected={contactsTab} onClick={() => setContactsTab(true)} className={`border-b-2 py-2 text-sm ${contactsTab ? 'border-[var(--color-primary)] text-[var(--color-primary)]' : 'border-transparent text-ink-soft'}`}>مخاطبین</button>
        </div>}
        {!active && contactsTab ? <VoiceContacts onSelect={value => { setNumber(value); setContactsTab(false); }} /> : <div id="voice-dial-panel" role={!active ? 'tabpanel' : undefined} aria-labelledby={!active ? 'voice-dial-tab' : undefined} className="grid gap-3">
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
          {phase === 'failed' && error ? 'تماس برقرار نشد' : labels[phase]}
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

        {!active && !waitingLock && permission === 'default' && (
          <button type="button" className="text-xs text-accent underline underline-offset-4"
            onClick={async () => setPermission(await enableNotifications())}>
            فعال‌سازی اعلان تماس ورودی
          </button>
        )}
        {!active && !waitingLock && permission === 'denied' && (
          <p className="text-xs leading-5">برای دریافت اعلان تماس، در تنظیمات سایت اجازهٔ اعلان‌ها را بدهید.</p>
        )}
        {!active && !waitingLock && permission === 'unsupported' && (
          <p className="text-xs leading-5">برای دریافت اعلان تماس، پنل را با HTTPS در مرورگر دسکتاپ باز کنید. <bdi dir="ltr">voice_notification_unavailable</bdi></p>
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
        {active && caller && <ContactSummary caller={caller} />}
        {phase === 'incoming' ? (
          <div className="space-y-3 py-1">
            <div className="flex items-center justify-center gap-4">
            <button ref={answerButton} type="button" onClick={() => action('answer')} aria-label="پاسخ" className="grid h-14 w-14 place-items-center rounded-full bg-[var(--color-success)] text-xl text-white shadow-md transition hover:opacity-90 active:scale-95">
              <Icon icon={phoneIncomingIcon} />
            </button>
            <button type="button" onClick={() => action('end')} aria-label="رد تماس" className="grid h-14 w-14 place-items-center rounded-full bg-[var(--color-danger)] text-xl text-white shadow-md transition hover:opacity-90 active:scale-95">
              <Icon icon={phoneOffIcon} />
            </button>
          </div>
        </div>
        ) : active ? (
          <div className="space-y-3 py-1">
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

        </div>}
        {answered && blockedAudio && <button type="button" className="p-2 text-sm underline" onClick={playRemote}>برای پخش صدای تماس کلیک کنید</button>}
        {answered && packetWarning && <p role="alert" className="text-xs leading-5">{packetWarning}</p>}
        {error && <p role="alert" className="rounded-lg border border-[var(--color-danger)] px-3 py-2 text-xs leading-5 text-[var(--color-danger)]">{error}</p>}
      </div>
      </section>}
    </>
  );
}
