import { Web } from 'sip.js';

/** One tab in this browser owns registration; waiting tabs take over when it closes. */
export function acquireManagerLock(key: string, leader: () => void, waiting: () => void) {
  let active = true;
  let release: (() => void) | undefined;
  const name = `sedasanj-voice:${key}`;
  const locks = typeof navigator === 'undefined' ? undefined : navigator.locks;
  if (!locks?.request) {
    leader();
    return () => { active = false; };
  }
  const hold = async () => {
    if (!active) return;
    const held = new Promise<void>(resolve => { release = resolve; });
    leader();
    await held;
  };
  void (async () => {
    const acquired = await locks.request(name, { ifAvailable: true }, async lock => {
      if (!lock || !active) return false;
      await hold();
      return true;
    });
    if (!active || acquired) return;
    waiting();
    await locks.request(name, async lock => { if (lock) await hold(); });
  })().catch(() => { if (active) leader(); });
  return () => { active = false; release?.(); };
}

// SIP.js 0.21 installs anonymous window handlers synchronously and never removes them.
export function createManager(server: string, options: Web.SessionManagerOptions) {
  const listeners = new AbortController();
  const original = window.addEventListener;
  const descriptor = Object.getOwnPropertyDescriptor(window, 'addEventListener');
  try {
    window.addEventListener = function (type: string, listener: EventListenerOrEventListenerObject, opts?: boolean | AddEventListenerOptions) {
      if ((type === 'online' || type === 'beforeunload') && opts === undefined) {
        opts = { signal: listeners.signal };
      }
      original.call(window, type, listener, opts);
    };
    const phone = new Web.SessionManager(server, options);
    return { phone, disconnect() { listeners.abort(); return phone.disconnect(); } };
  } catch (error) {
    listeners.abort();
    throw error;
  } finally {
    if (descriptor) Object.defineProperty(window, 'addEventListener', descriptor);
    else Reflect.deleteProperty(window, 'addEventListener');
  }
}
