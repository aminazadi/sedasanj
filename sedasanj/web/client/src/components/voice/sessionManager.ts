import { Web } from 'sip.js';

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
