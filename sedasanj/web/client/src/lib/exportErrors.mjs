const MESSAGES = {
  export_not_found: "این خروجی پیدا نشد؛ فهرست را تازه کنید.",
  export_not_ready: "این خروجی هنوز آماده نیست؛ چند لحظه بعد دوباره بررسی کنید.",
  export_expired: "مدت نگهداری این خروجی گذشته است؛ یک خروجی جدید بسازید.",
  export_empty: "برای این فیلترها داده‌ای پیدا نشد؛ بازه یا فیلترها را تغییر دهید.",
  export_too_large: "حجم داده‌های انتخابی از سقف خروجی بیشتر است؛ بازه را کوتاه‌تر کنید.",
  export_quota_exceeded: "سقف خروجی‌های هم‌زمان یا روزانه پر شده است؛ بعداً دوباره تلاش کنید.",
  export_unsupported_format: "این نوع خروجی پشتیبانی نمی‌شود.",
  export_storage_unavailable: "آماده‌سازی خروجی انجام نشد؛ چند دقیقه بعد دوباره تلاش کنید.",
  export_canceled: "این خروجی لغو شده است.",
  panel_access_denied: "دسترسی این بخش برای حساب شما فعال نیست.",
  invalid_request: "درخواست معتبر نیست؛ فیلترها را بررسی کنید.",
};

export function exportErrorMessage(code, fallback = "خروجی آماده نشد؛ دوباره تلاش کنید.") {
  if (!code) return fallback;
  return MESSAGES[code] ?? fallback;
}
