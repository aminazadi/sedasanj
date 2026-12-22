import type { TokenPair } from "./types";

const integerFormat = new Intl.NumberFormat("fa-IR");
const twoDigitFormat = new Intl.NumberFormat("fa-IR", {
  minimumIntegerDigits: 2,
  useGrouping: false,
});

function toPersianDigits(value: string | number): string {
  return String(value).replace(/\d/g, (digit) => "۰۱۲۳۴۵۶۷۸۹"[Number(digit)]);
}

function toLatinDigits(value: string): string {
  return value
    .replace(/[۰-۹]/g, (digit) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit)))
    .replace(/[٠-٩]/g, (digit) => String("٠١٢٣٤٥٦٧٨٩".indexOf(digit)));
}

// Session storage model (WSTG-SESS-04): the refresh token lives only in an HttpOnly cookie that
// scripts cannot read, and the access token only in this module's memory. localStorage keeps a
// non-secret hint ("a refresh cookie probably exists") so logged-out visitors skip the refresh
// call, plus the pre-cookie token keys, which are read once to migrate existing sessions.
const SESSION_HINT_KEY = "cbi.session";
const LEGACY_ACCESS_KEY = "cbi.access";
const LEGACY_REFRESH_KEY = "cbi.refresh";
const TRANSPORT_HEADERS = { "X-Auth-Transport": "cookie" };

function readStorage(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function writeStorage(key: string, value: string | null) {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {
    /* storage unavailable: the session then lasts until the tab reloads */
  }
}

let accessToken: string | null = null;

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
  ) {
    super(message);
  }
}

export const tokens = {
  access: () => accessToken,
  /** True when a refresh cookie (or a pre-cookie stored token) may exist. */
  hasSession: () => readStorage(SESSION_HINT_KEY) === "1" || readStorage(LEGACY_REFRESH_KEY) !== null,
  save(pair: TokenPair) {
    accessToken = pair.access_token;
    writeStorage(SESSION_HINT_KEY, "1");
    writeStorage(LEGACY_ACCESS_KEY, null);
    writeStorage(LEGACY_REFRESH_KEY, null);
  },
  clear() {
    accessToken = null;
    writeStorage(SESSION_HINT_KEY, null);
    writeStorage(LEGACY_ACCESS_KEY, null);
    writeStorage(LEGACY_REFRESH_KEY, null);
  },
};

async function parseError(response: Response): Promise<ApiError> {
  let code = "internal";
  let message = response.statusText;
  try {
    const body = await response.json();
    code = body?.error?.code ?? code;
    message = body?.error?.message ?? message;
  } catch {
    /* non-JSON error body */
  }
  return new ApiError(response.status, code, message);
}

let refreshInFlight: Promise<boolean> | null = null;

async function doRefresh(): Promise<boolean> {
  if (!tokens.hasSession()) return false;
  // One-time migration: a session stored before cookies existed still presents its old token
  // in the body; the server answers by setting the cookie, and save() deletes the old keys.
  const legacy = readStorage(LEGACY_REFRESH_KEY);
  const send = () => fetch("/v1/auth/refresh", {
    method: "POST",
    headers: { "Content-Type": "application/json", ...TRANSPORT_HEADERS },
    body: JSON.stringify({ refresh_token: legacy ?? "" }),
  });
  let response = await send();
  if (response.status === 401 && !legacy) {
    // Another tab may have rotated the cookie a moment ago; retry once with the fresh one.
    await new Promise((resolve) => setTimeout(resolve, 400));
    response = await send();
  }
  if (response.status === 401 || response.status === 403) {
    tokens.clear();
    return false;
  }
  if (!response.ok) return false;
  tokens.save((await response.json()) as TokenPair);
  return true;
}

export async function refreshSession(): Promise<boolean> {
  if (refreshInFlight) return refreshInFlight;
  refreshInFlight = doRefresh().finally(() => {
    refreshInFlight = null;
  });
  return refreshInFlight;
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  retry?: boolean;
  raw?: boolean;
  headers?: Record<string, string>;
  signal?: AbortSignal;
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, retry = true, raw = false } = options;
  const headers: Record<string, string> = { ...TRANSPORT_HEADERS, ...options.headers };
  const access = tokens.access();
  if (access) headers.Authorization = `Bearer ${access}`;
  const isForm = typeof FormData !== "undefined" && body instanceof FormData;
  const isBinary = typeof Blob !== "undefined" && body instanceof Blob;
  if (body !== undefined && !isForm) {
    headers["Content-Type"] = isBinary ? "application/octet-stream" : "application/json";
  }

  const response = await fetch(path, {
    method,
    headers,
    body: body === undefined ? undefined : isForm || isBinary ? (body as FormData | Blob) : JSON.stringify(body),
    redirect: raw ? "manual" : "follow",
    signal: options.signal,
  });

  if (response.status === 401 && retry && (await refreshSession())) {
    return request<T>(path, { ...options, retry: false });
  }
  if (!response.ok) throw await parseError(response);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export interface DownloadOptions {
  signal?: AbortSignal;
  /** Called as the response body streams in; total is null when the server omits Content-Length. */
  onProgress?: (loaded: number, total: number | null) => void;
}

/** Downloads an authenticated file (CSV export, template) through the browser's save dialog. */
export async function downloadFile(path: string, filename: string, options: DownloadOptions = {}): Promise<void> {
  const send = () => fetch(path, {
    headers: { Authorization: `Bearer ${tokens.access() ?? ""}` },
    signal: options.signal,
  });
  let response = await send();
  if (response.status === 401 && (await refreshSession())) response = await send();
  if (!response.ok) throw await parseError(response);
  const header = response.headers.get("Content-Length");
  const headerTotal = header === null ? NaN : Number(header);
  const total = Number.isFinite(headerTotal) && headerTotal > 0 ? headerTotal : null;
  let blob: Blob;
  if (response.body) {
    const reader = response.body.getReader();
    const chunks: BlobPart[] = [];
    let loaded = 0;
    options.onProgress?.(0, total);
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      if (value) {
        chunks.push(value as BlobPart);
        loaded += value.byteLength;
        options.onProgress?.(loaded, total);
      }
    }
    blob = new Blob(chunks, { type: response.headers.get("Content-Type") ?? "application/octet-stream" });
  } else {
    blob = await response.blob();
    options.onProgress?.(blob.size, total ?? blob.size);
  }
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

/** Fetches an authenticated binary response (audio) as a Blob, refreshing the session once on 401. */
export async function fetchAuthorizedBlob(path: string): Promise<Blob | null> {
  const send = () => fetch(path, { headers: { Authorization: `Bearer ${tokens.access() ?? ""}` } });
  let response = await send();
  if (response.status === 401 && (await refreshSession())) response = await send();
  if (response.status === 404) return null;
  if (!response.ok) throw await parseError(response);
  return response.blob();
}

export function query(params: Record<string, string | number | undefined | null>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") search.set(key, String(value));
  }
  const encoded = search.toString();
  return encoded ? `?${encoded}` : "";
}

export const fmt = {
  digits: toPersianDigits,
  latinDigits: toLatinDigits,
  int: (value: number) => integerFormat.format(Math.round(value)),
  decimal: (value: number, maximumFractionDigits = 1) =>
    new Intl.NumberFormat("fa-IR", { maximumFractionDigits }).format(value),
  toman: (value: number) => `${integerFormat.format(Math.round(value))} تومان`,
  minutes: (seconds: number) => `${integerFormat.format(Math.round(seconds / 60))} دقیقه`,
  duration: (ms: number) => {
    const total = Math.round(ms / 1000);
    const minutes = Math.floor(total / 60);
    const seconds = total % 60;
    return `${integerFormat.format(minutes)}:${twoDigitFormat.format(seconds)}`;
  },
  dateTime: (iso: string) =>
    new Date(iso).toLocaleString("fa-IR-u-ca-persian", {
      dateStyle: "short",
      timeStyle: "short",
      timeZone: "Asia/Tehran",
    }),
  time: (iso: string) =>
    new Date(iso).toLocaleTimeString("fa-IR", {
      hour: "2-digit",
      minute: "2-digit",
      timeZone: "Asia/Tehran",
    }),
  date: (iso: string) =>
    new Date(iso).toLocaleDateString("fa-IR-u-ca-persian", { timeZone: "Asia/Tehran" }),
  calendarDate: (value: string) => {
    const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(value);
    if (!match) {
      return new Date(value).toLocaleDateString("fa-IR-u-ca-persian", { timeZone: "Asia/Tehran" });
    }
    const utc = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3]), 12));
    return utc.toLocaleDateString("fa-IR-u-ca-persian", { timeZone: "UTC" });
  },
  percent: (value: number) => `${integerFormat.format(Math.round(value))}٪`,
};

export const STATUS_LABELS: Record<string, string> = {
  answered: "پاسخ‌داده‌شده",
  missed: "بی‌پاسخ",
  no_answer: "بی‌پاسخ",
  busy: "مشغول",
  congestion: "اختلال / اشغال مسیر",
  failed: "ناموفق",
  canceled: "لغوشده",
  voicemail: "پیام‌گیر صوتی",
  received: "دریافت‌شده",
  reserved: "رزرو اعتبار",
  stored: "ذخیره‌شده",
  transcribing: "در حال پیاده‌سازی",
  transcribed: "در صف تحلیل متن",
  correcting: "در حال تصحیح متن",
  emotion_queued: "در صف تحلیل لحن",
  emotion_analyzing: "در حال تحلیل لحن",
  analyzing: "در حال تحلیل",
  analyzed: "تحلیل شد",
  billed: "محاسبه شد",
  notified: "اطلاع‌رسانی شد",
  complete: "کامل",
  no_speech: "بدون گفتار",
  failed_retryable: "خطای موقت",
  failed_terminal: "خطای نهایی",
};

export const MEETING_STATUS_LABELS: Record<string, string> = {
  receiving: "در حال دریافت",
  processing: "در حال پردازش",
  complete: "کامل",
  failed_retryable: "خطای موقت",
  failed_terminal: "ناموفق",
  canceled: "لغوشده",
};

export const SENTIMENT_LABELS: Record<string, string> = {
  angry: "عصبانی",
  sad: "ناراحت",
  neutral: "خنثی",
  satisfied: "راضی",
  happy: "خوشحال",
};

export const SALES_OUTCOME_LABELS: Record<string, string> = {
  won: "فروش موفق",
  lost: "فروش ناموفق",
  follow_up: "نیازمند پیگیری",
  interested: "علاقه‌مند",
  not_qualified: "فاقد شرایط",
  unknown: "نامشخص",
};

export const TRAJECTORY_LABELS: Record<string, string> = {
  improved: "بهبود",
  worsened: "افت",
  stable: "ثابت",
};

export const INTENT_LABELS: Record<string, string> = {
  technical_support: "پشتیبانی فنی",
  sales_inquiry: "استعلام فروش",
  complaint: "شکایت",
  consultation: "مشاوره",
  billing: "امور مالی",
  other: "سایر",
};

export const TASK_STATUS_LABELS: Record<string, string> = {
  open: "باز",
  in_progress: "در حال انجام",
  done: "انجام شده",
};

export const TASK_PRIORITY_LABELS: Record<string, string> = {
  high: "بالا",
  normal: "معمولی",
  low: "پایین",
};
