export type Phase = 'idle' | 'incoming' | 'dialing' | 'ringing' | 'earlyMedia' | 'answering' | 'connected' | 'held' | 'ending' | 'busy' | 'unavailable' | 'rejected' | 'failed' | 'ended';

export const labels: Record<Phase, string> = {
  idle: 'شماره‌گیر', incoming: 'تماس ورودی', dialing: 'در حال شماره‌گیری', ringing: 'در حال زنگ خوردن',
  earlyMedia: 'در حال پخش صدای شبکه', answering: 'در حال پاسخ', connected: 'در حال مکالمه',
  held: 'در انتظار', ending: 'در حال قطع تماس', busy: 'مقصد مشغول است؛ بعداً تماس بگیرید.',
  unavailable: 'مقصد در دسترس نیست؛ شماره را بررسی کنید.', rejected: 'تماس رد شد؛ بعداً تلاش کنید.',
  failed: 'تماس برقرار نشد؛ اتصال و مجوز میکروفون را بررسی کنید.', ended: 'تماس پایان یافت',
};

// Asterisk's built-in emergency numbers plus the ones the deployment lists.
const EMERGENCY = ['110', '112', '115', '125', '911'];

function emergencyDigits(value: string): string {
  return value.replace(/[^0-9]/g, '').replace(/^0+/, '');
}

/**
 * Normalize a typed destination or return '' when it is not safe to place in a SIP URI.
 * Accepted: 1-32 digits with an optional single leading '+', or a feature code made of
 * digits, '*' and '#' (at most 32 characters, at least one digit). Emergency numbers are
 * refused in every spelling because a browser cannot report its location.
 */
export function dialNumber(input: string): string {
  const normalized = input.replace(/[۰-۹٠-٩]/g, digit => String(digit.charCodeAt(0) & 15))
    .replace(/[\s()\-]/g, '');
  const plain = /^\+?[0-9]{1,32}$/.test(normalized);
  const feature = /^[0-9*#]{1,32}$/.test(normalized) && /[0-9]/.test(normalized) && /[*#]/.test(normalized);
  if (!plain && !feature) return '';
  const digits = emergencyDigits(normalized);
  if ([...EMERGENCY].includes(digits)) return '';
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
