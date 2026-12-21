export type BridgeStatus = { online: boolean; host_uuid: string | null };
export type Presence = { states: Record<string, number> };

const hints = ['در حال استفاده', 'اشغال', 'خارج از دسترس', 'در حال زنگ خوردن', 'در حالت انتظار'];

export function hintLabel(state?: number) {
  if (state === undefined || !Number.isInteger(state) || state < 0 || state > 31) return 'نامشخص';
  if (state === 0) return 'آزاد';
  return hints.filter((_, bit) => state & (1 << bit)).join('، ');
}

export function watchBridge<T>(
  load: (signal: AbortSignal) => Promise<T>,
  update: (status: T | null | undefined) => void,
  interval = 15000,
  pauseWhenHidden = true,
) {
  let current: AbortController | undefined;
  let timer: number;
  function cancel() {
    window.clearTimeout(timer);
    current?.abort();
    current = undefined;
  }
  async function refresh() {
    if (current && !document.hidden) update(null);
    cancel();
    if (pauseWhenHidden && document.hidden) return update(undefined);
    timer = window.setTimeout(refresh, interval);
    const controller = new AbortController();
    current = controller;
    const timeout = interval > 8000 ? window.setTimeout(() => controller.abort(), 8000) : undefined;
    controller.signal.onabort = () => window.clearTimeout(timeout);
    const status = await load(controller.signal).catch(() => null);
    window.clearTimeout(timeout);
    if (current === controller) {
      current = undefined;
      update(controller.signal.aborted ? null : status);
    }
  }
  void refresh();
  document.addEventListener('visibilitychange', refresh);
  return () => {
    document.removeEventListener('visibilitychange', refresh);
    cancel();
  };
}
