import { useEffect, useState } from "react";
import ToggleSwitch from "@cbi/web-shared/components/ToggleSwitch";
import { fmt, request } from "../api";
import { ErrorBox, Loading } from "../components/Widgets";

interface ProxyRoute {
  route: string;
  label: string;
  enabled: boolean;
  scheme: string;
  host: string;
  port: number | null;
  username: string;
  has_password: boolean;
  configured: boolean;
  usable: boolean;
  hint: string;
  platforms: string[];
}

interface ProbeResult { ok: boolean; latency_ms: number; detail: string }

const PLATFORM_NAMES: Record<string, string> = {
  telegram: "تلگرام",
  bale: "بله",
  rubika: "روبیکا",
  soroush: "سروش",
};
const SCHEMES = [
  { value: "socks5", label: "socks5 — نام دامنه در پروکسی حل می‌شود (پیشنهادی)" },
  { value: "socks5h", label: "socks5h — نام دامنه روی سرور خودمان حل می‌شود" },
  { value: "http", label: "http" },
  { value: "https", label: "https" },
];

function ProxyCard({ route, onSaved }: { route: ProxyRoute; onSaved: (value: ProxyRoute) => void }) {
  const [values, setValues] = useState({
    scheme: route.scheme,
    host: route.host,
    port: route.port === null ? "" : String(route.port),
    username: route.username,
    password: "",
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [probe, setProbe] = useState<ProbeResult | null>(null);

  function reset(next: ProxyRoute) {
    setValues({
      scheme: next.scheme,
      host: next.host,
      port: next.port === null ? "" : String(next.port),
      username: next.username,
      password: "",
    });
  }

  async function save(patch: { enabled?: boolean }) {
    setBusy(true); setError(null); setNotice(null); setProbe(null);
    try {
      const body: Record<string, unknown> = {
        scheme: values.scheme,
        host: values.host.trim(),
        port: values.port.trim() === "" ? undefined : Number(values.port),
        username: values.username.trim(),
        ...patch,
      };
      // Only send the password when the operator typed a new one: an omitted value keeps the
      // stored secret, and an explicit empty string clears it.
      if (values.password !== "") body.password = values.password;
      const saved = await request<ProxyRoute>(`/v1/admin/messenger/proxy/${route.route}`, { method: "PATCH", body });
      setNotice("ذخیره شد."); reset(saved); onSaved(saved);
    } catch (reason) { setError((reason as Error).message); } finally { setBusy(false); }
  }

  async function test() {
    setBusy(true); setError(null); setProbe(null);
    try {
      // A route covers several platforms; the first one is the one that actually needs it.
      setProbe(await request<ProbeResult>(`/v1/admin/messenger/proxy/${route.route}/test`, {
        method: "POST",
        body: { platform: route.platforms[0] },
      }));
    } catch (reason) { setError((reason as Error).message); } finally { setBusy(false); }
  }

  const status = route.usable ? "فعال" : route.configured ? "پیکربندی شده، غیرفعال" : "پیکربندی نشده";
  const tone = route.usable ? "bg-emerald-50 text-emerald-700" : route.configured ? "bg-amber-50 text-amber-700" : "bg-slate-100 text-slate-500";

  return (
    <section className="card space-y-4" aria-label={route.label}>
      <header className="flex flex-wrap items-center gap-3">
        <div className="min-w-0 flex-1">
          <h2 className="font-bold">پروکسی {route.label}</h2>
          <p className="text-xs text-slate-500">
            برای {route.platforms.map((platform) => PLATFORM_NAMES[platform] ?? platform).join("، ")}
          </p>
        </div>
        <span className={`rounded-full px-3 py-1 text-xs font-bold ${tone}`}>{status}</span>
      </header>
      <ErrorBox message={error} />
      {notice ? <div className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-700">{notice}</div> : null}
      <div className="grid gap-3 md:grid-cols-2">
        <label>
          <span className="label">نوع پروکسی</span>
          <select className="input" value={values.scheme} disabled={busy}
            onChange={(event) => setValues({ ...values, scheme: event.target.value })}>
            {SCHEMES.map((scheme) => <option key={scheme.value} value={scheme.value}>{scheme.label}</option>)}
          </select>
        </label>
        <label>
          <span className="label">آدرس سرور پروکسی</span>
          <input className="input" dir="ltr" autoComplete="off" placeholder="proxy.example.com"
            value={values.host} disabled={busy}
            onChange={(event) => setValues({ ...values, host: event.target.value })} />
        </label>
        <label>
          <span className="label">پورت</span>
          <input className="input" dir="ltr" inputMode="numeric" placeholder="1080"
            value={values.port} disabled={busy}
            onChange={(event) => setValues({ ...values, port: event.target.value.replace(/[^0-9]/g, "") })} />
        </label>
        <label>
          <span className="label">نام کاربری (اختیاری)</span>
          <input className="input" dir="ltr" autoComplete="off"
            value={values.username} disabled={busy}
            onChange={(event) => setValues({ ...values, username: event.target.value })} />
        </label>
        <label className="md:col-span-2">
          <span className="label">رمز عبور (اختیاری)</span>
          <input className="input" dir="ltr" type="password" autoComplete="new-password"
            value={values.password} disabled={busy}
            placeholder={route.has_password ? "رمز ذخیره شده است؛ برای تغییر مقدار جدید بنویسید" : "وارد نشده"}
            onChange={(event) => setValues({ ...values, password: event.target.value })} />
        </label>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <button className="btn" disabled={busy} onClick={() => void save({})}>ذخیره</button>
        <button className="btn-ghost" disabled={busy || !route.configured} onClick={() => void test()}>تست اتصال</button>
        <ToggleSwitch checked={route.enabled} disabled={busy} onChange={(checked) => void save({ enabled: checked })} label="فعال" />
        {probe ? (
          <span className={`text-sm ${probe.ok ? "text-emerald-700" : "text-rose-700"}`}>
            {probe.detail} {probe.ok ? `(${fmt.int(probe.latency_ms)} میلی‌ثانیه)` : ""}
          </span>
        ) : null}
      </div>
      {route.hint ? <p className="text-xs text-slate-500">مسیر فعلی: <bdi dir="ltr" className="font-mono">{route.hint}</bdi></p> : null}
    </section>
  );
}

export default function MessengerSettings() {
  const [routes, setRoutes] = useState<ProxyRoute[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    request<ProxyRoute[]>("/v1/admin/messenger/proxy").then(setRoutes).catch((reason) => setError(reason.message));
  }, []);
  if (!routes) return error ? <ErrorBox message={error} /> : <Loading />;
  return (
    <div className="w-full min-w-0 space-y-4">
      <div>
        <h1 className="text-2xl font-bold">اتصال پیام‌رسان‌ها</h1>
        <p className="mt-1 text-sm leading-6 text-slate-500">
          در ایران دسترسی به تلگرام معمولاً فقط از طریق پروکسی ممکن است، در حالی که بله، روبیکا و سروش
          گاهی مستقیم در دسترس‌اند. به همین دلیل پروکسی برای هر مسیر جداگانه تنظیم می‌شود. رمز عبور
          رمزنگاری ذخیره می‌شود و دیگر نمایش داده نمی‌شود.
        </p>
      </div>
      <ErrorBox message={error} />
      {routes.map((route) => (
        <ProxyCard key={route.route} route={route}
          onSaved={(saved) => setRoutes(routes.map((item) => (item.route === saved.route ? saved : item)))} />
      ))}
    </div>
  );
}
