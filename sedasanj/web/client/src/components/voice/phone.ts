export type Phase = 'idle' | 'incoming' | 'dialing' | 'ringing' | 'earlyMedia' | 'answering' | 'connected' | 'held' | 'ending' | 'busy' | 'unavailable' | 'rejected' | 'failed' | 'ended';

export const labels: Record<Phase, string> = {
  idle: 'شماره‌گیر', incoming: 'تماس ورودی', dialing: 'در حال شماره‌گیری', ringing: 'در حال زنگ خوردن',
  earlyMedia: 'در حال پخش صدای شبکه', answering: 'در حال پاسخ', connected: 'در حال مکالمه',
  held: 'در انتظار', ending: 'در حال قطع تماس', busy: 'مقصد مشغول است؛ بعداً تماس بگیرید.',
  unavailable: 'مقصد در دسترس نیست؛ شماره را بررسی کنید.', rejected: 'تماس رد شد؛ بعداً تلاش کنید.',
  failed: 'تماس برقرار نشد؛ اتصال و مجوز میکروفون را بررسی کنید.', ended: 'تماس پایان یافت',
};

export function dialNumber(input: string): string {
  const normalized = input.replace(/[۰-۹٠-٩]/g, digit => String(digit.charCodeAt(0) & 15)).replace(/[ ()-]/g, '');
  return /^\+?[0-9]{2,15}$/.test(normalized) ? normalized : '';
}

export function blockedDestination(number: string, emergency: string[]): boolean {
  if (!number || /^(?:\+|00)/.test(number)) return true;
  const local = number.replace(/^0+/, '');
  return ['110', '112', '115', '125', ...emergency].includes(local);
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

export function tone(phase: Phase) {
  switch (phase) {
    case 'incoming': return { hz: 660, on: 0.8, off: 2, count: Infinity };
    case 'ringing': return { hz: 425, on: 1, off: 4, count: Infinity };
    case 'busy': return { hz: 425, on: 0.5, off: 0.5, count: 3 };
    case 'failed': case 'unavailable': return { hz: 425, on: 0.25, off: 0.25, count: 3 };
    case 'ended': case 'rejected': return { hz: 360, on: 0.15, off: 0, count: 1 };
    default: return null;
  }
}
