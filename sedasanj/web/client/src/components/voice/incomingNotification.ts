export function notificationPermission() {
  if (!window.isSecureContext || !window.Notification) return 'unsupported';
  return window.Notification.permission;
}

export async function enableNotifications() {
  if (notificationPermission() !== 'default') return notificationPermission();
  try {
    return await window.Notification.requestPermission();
  } catch {
    return notificationPermission();
  }
}

let startupRequest: ReturnType<typeof enableNotifications> | undefined;

export function requestOnPanelLoad() {
  if (notificationPermission() !== 'default') return Promise.resolve(notificationPermission());
  return startupRequest ??= enableNotifications();
}

export function notifyCaller(
  phone: string,
  lookup: (signal: AbortSignal) => Promise<{ name: string | null }>,
  reveal: () => void,
  unavailable: () => void,
) {
  const controller = new AbortController();
  let close: (() => void) | undefined;
  const show = (name?: string | null) => {
    if (controller.signal.aborted) return;
    clearTimeout(timer);
    controller.abort();
    close = notifyIncoming(reveal, unavailable, phone, name);
  };
  const timer = setTimeout(() => show(), 800);
  if (/\d{3}/.test(phone)) {
    void lookup(controller.signal).then(result => show(result.name), () => show());
  } else {
    show();
  }
  return () => {
    clearTimeout(timer);
    controller.abort();
    close?.();
  };
}

export function notifyIncoming(
  reveal: () => void, unavailable: () => void, phone: string, name?: string | null,
) {
  if (notificationPermission() !== 'granted') return;
  try {
    const alert = new window.Notification('تماس ورودی', {
      body: [name?.trim(), `\u2066${phone}\u2069`].filter(Boolean).join(' • '),
      dir: 'rtl', lang: 'fa', icon: '/favicon.webp', silent: true, requireInteraction: true,
    });
    function dismiss() {
      alert.onclick = null;
      alert.onerror = null;
      alert.close();
    }
    alert.onclick = () => {
      window.focus();
      reveal();
      dismiss();
    };
    alert.onerror = () => {
      dismiss();
      unavailable();
    };
    return dismiss;
  } catch {
    // Some browsers only support persistent service worker notifications.
    unavailable();
  }
}
