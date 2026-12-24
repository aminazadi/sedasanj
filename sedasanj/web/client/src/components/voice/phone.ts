export type Phase = 'idle' | 'incoming' | 'dialing' | 'ringing' | 'earlyMedia' | 'answering' | 'connected' | 'held' | 'ending' | 'busy' | 'unavailable' | 'rejected' | 'failed' | 'ended';

export const labels: Record<Phase, string> = {
  idle: 'شماره‌گیر', incoming: 'تماس ورودی', dialing: 'در حال شماره‌گیری', ringing: 'در حال زنگ خوردن',
  earlyMedia: 'در حال پخش صدای شبکه', answering: 'در حال پاسخ', connected: 'در حال مکالمه',
  held: 'در انتظار', ending: 'در حال قطع تماس', busy: 'مقصد مشغول است؛ بعداً تماس بگیرید.',
  unavailable: 'مقصد در دسترس نیست؛ شماره را بررسی کنید.', rejected: 'تماس رد شد؛ بعداً تلاش کنید.',
  failed: 'تماس برقرار نشد؛ اتصال و مجوز میکروفون را بررسی کنید.', ended: 'تماس پایان یافت',
};

// Deployment denylist, not a claim to cover every emergency number worldwide.
// The PBX must apply the same policy because the browser is not an emergency-calling device.
const EMERGENCY = ['000', '110', '112', '115', '125', '911', '999'];

function emergencyDigits(value: string): string {
  return value.replace(/[^0-9]/g, '').replace(/^0+/, '');
}

/**
 * Normalize a typed destination or return '' when it is not safe to place in a SIP URI.
 * Accepted: 1-32 digits with an optional single leading '+'. Feature codes are
 * deliberately disabled until each FreePBX feature has an explicit authorization policy.
 * Deployment-listed emergency numbers are refused because a browser cannot report its location.
 */
export function dialNumber(input: string): string {
  const normalized = input.replace(/[۰-۹٠-٩]/g, digit => String(digit.charCodeAt(0) & 15))
    .replace(/[\s()\-]/g, '');
  if (!/^\+?[0-9]{1,32}$/.test(normalized)) return '';
  if (blockedDestination(normalized, [])) return '';
  return normalized;
}

export function blockedDestination(number: string, emergency: string[]): boolean {
  if (!number) return true;
  const digits = emergencyDigits(number);
  return [...EMERGENCY, ...emergency].some(code => emergencyDigits(String(code)) === digits);
}

/** SIP user part: '#' is not legal raw in a URI user, so send it escaped. */
export function dialUri(destination: string, domain: string): string {
  return `sip:${destination.replace(/#/g, '%23')}@${domain}`;
}

/** mm:ss, or h:mm:ss past one hour. */
export function formatDuration(total: number): string {
  const seconds = Math.max(0, Math.floor(total));
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const rest = seconds % 60;
  const pad = (value: number) => String(value).padStart(2, '0');
  return `${hours ? hours + ':' : ''}${pad(minutes)}:${pad(rest)}`;
}

// DTMF pairs: the two frequencies a phone plays for each keypad key.
const DTMF: Record<string, readonly [number, number]> = {
  '1': [697, 1209], '2': [697, 1336], '3': [697, 1477],
  '4': [770, 1209], '5': [770, 1336], '6': [770, 1477],
  '7': [852, 1209], '8': [852, 1336], '9': [852, 1477],
  '*': [941, 1209], '0': [941, 1336], '#': [941, 1477],
};

/** The two tones one keypad key sends, or [] for a key without a DTMF pair. */
export function dtmf(key: string): number[] {
  const pair = DTMF[key];
  return pair ? [...pair] : [];
}

/**
 * A short opening beep plays at the call press, before the entered digits
 * start replaying. Keys without a DTMF pair (such as '+') keep their slot so
 * the rhythm still follows what was typed.
 */
export const dialLead = [600];

/** When the opening beep and each entered digit's tone play, and when ringback takes over. */
export function dialPlan(digits: string): { steps: { at: number; hz: number[]; on: number }[]; ringAt: number } {
  if (!digits) return { steps: [], ringAt: 0 };
  const step = 0.18;
  const lead = 0.24;
  const steps: { at: number; hz: number[]; on: number }[] = [{ at: 0, hz: [...dialLead], on: 0.12 }];
  let index = 0;
  for (const key of digits) {
    const hz = dtmf(key);
    if (hz.length) steps.push({ at: lead + index * step, hz, on: 0.12 });
    index++;
  }
  return { steps, ringAt: lead + index * step };
}

export const iceProbeTimeout = 1500;

function relayCandidate(candidate: RTCIceCandidate | null): boolean {
  if (!candidate) return false;
  return candidate.type === 'relay' || (candidate.candidate ?? '').includes(' typ relay');
}

/**
 * Allocate a relay candidate on one TURN server and resolve true when it works.
 * Used to skip an unreachable TURN server (for example a private address that
 * only VPN or LAN clients can reach) instead of delaying every call.
 */
export function probeIceServer(server: RTCIceServer, timeout = iceProbeTimeout): Promise<boolean> {
  if (typeof RTCPeerConnection === 'undefined') return Promise.resolve(false);
  return new Promise(resolve => {
    let pc: RTCPeerConnection;
    try {
      pc = new RTCPeerConnection({ iceServers: [server], iceTransportPolicy: 'relay' });
    } catch {
      resolve(false);
      return;
    }
    let settled = false;
    let timer: ReturnType<typeof setTimeout>;
    const finish = (reachable: boolean) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      pc.onicecandidate = null;
      pc.close();
      resolve(reachable);
    };
    timer = setTimeout(() => finish(false), timeout);
    pc.onicecandidate = event => {
      if (relayCandidate(event.candidate)) finish(true);
    };
    try {
      pc.createDataChannel('ice-probe');
      void pc.createOffer().then(offer => pc.setLocalDescription(offer)).catch(() => finish(false));
    } catch {
      finish(false);
    }
  });
}

export async function selectIceServers(
  servers: RTCIceServer[],
  probe: (server: RTCIceServer) => Promise<boolean> = probeIceServer,
): Promise<RTCIceServer[]> {
  if (servers.length <= 1) return servers;
  for (const server of servers) {
    if (await probe(server)) return [server];
  }
  return servers;
}

export function rejection(code: number): Phase {
  if (code === 486 || code === 600) return 'busy';
  if (code === 603 || code === 403) return 'rejected';
  if ([404, 408, 480, 484].includes(code)) return 'unavailable';
  return code === 487 ? 'ended' : 'failed';
}

export function progress(current: Phase, status: number, playing: boolean): Phase {
  if (current !== 'dialing' && current !== 'ringing' && current !== 'earlyMedia') return current;
  if (playing) return 'earlyMedia';
  return status === 180 || status === 183 ? 'ringing' : current;
}

// Distinct audible feedback per state: ring, ringback, busy, congestion, rejection.
export function tone(phase: Phase) {
  switch (phase) {
    case 'incoming': return { hz: 440, on: 1, off: 3, count: Infinity };
    case 'ringing': return { hz: 425, on: 1, off: 4, count: Infinity };
    case 'busy': return { hz: 425, on: 0.5, off: 0.5, count: 3 };
    case 'failed': case 'unavailable': return { hz: 425, on: 0.25, off: 0.25, count: 3 };
    case 'rejected': return { hz: 400, on: 0.2, off: 0.1, count: 2 };
    case 'ended': return { hz: 360, on: 0.12, off: 0, count: 1 };
    default: return null;
  }
}

// Keep the ringback through early media: a 183 may still be silent while ICE
// connects, and dead air would look like a dropped call.
export function callTone(phase: Phase) {
  return tone(phase === 'earlyMedia' ? 'ringing' : phase);
}
