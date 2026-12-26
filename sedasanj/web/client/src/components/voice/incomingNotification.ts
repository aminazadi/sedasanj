export function notificationPermission() {
  if (!window.isSecureContext || !window.Notification) return 'unsupported';
  return window.Notification.permission;
}

export async function enableNotifications() {
  if (notificationPermission() !== 'default') return notificationPermission();
  try {
    return await window.Notification.requestPermission();
  } catch {
    return 'unsupported' as const;
  }
}

export function notifyIncoming(reveal: () => void, unavailable: () => void) {
  if (notificationPermission() !== 'granted') return;
  try {
    const alert = new window.Notification('تماس ورودی', {
      body: 'برای مشاهدهٔ تماس به تلفن سازمان برگردید.',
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
