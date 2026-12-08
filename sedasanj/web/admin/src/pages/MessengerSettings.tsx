import { PasswordInput } from "@cbi/web-shared/components/PasswordInput";
import { useToast } from "../components/Toast";
import { MessengerNav } from "../components/MessengerNav";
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
  const notify = useToast();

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
    setBusy(true);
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
      notify("ذخیره شد."); reset(saved); onSaved(saved);
    } catch (reason) { notify((reason as Error).message, "error"); } finally { setBusy(false); }
  }

  async function test() {
    setBusy(true);
    try {
      // A route covers several platforms; the first one is the one that actually needs it.
      const result = await request<ProbeResult>(`/v1/admin/messenger/proxy/${route.route}/test`, {
        method: "POST",
        body: { platform: route.platforms[0] },
      });
      const detail = result.ok ? `${result.detail} (${fmt.int(result.latency_ms)} میلی‌ثانیه)` : result.detail;
      notify(detail, result.ok ? "success" : "error");
    } catch (reason) { notify((reason as Error).message, "error"); } finally { setBusy(false); }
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
      <details><summary className="cursor-pointer font-bold">تنظیم پروکسی</summary><div className="mt-3 space-y-4">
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
        <div className="md:col-span-2">
          <label htmlFor="messenger-transport-password"><span className="label">رمز عبور (اختیاری)</span></label>
          <PasswordInput id="messenger-transport-password" className="input" dir="ltr" autoComplete="new-password"
            value={values.password} disabled={busy}
            placeholder={route.has_password ? "رمز ذخیره شده است؛ برای تغییر مقدار جدید بنویسید" : "وارد نشده"}
            onChange={(event) => setValues({ ...values, password: event.target.value })} />
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <button className="btn" disabled={busy} onClick={() => void save({})}>ذخیره</button>
        <button className="btn-ghost" disabled={busy || !route.configured} onClick={() => void test()}>تست اتصال</button>
        <ToggleSwitch checked={route.enabled} disabled={busy} onChange={(checked) => void save({ enabled: checked })} label="فعال" />
      </div>
      {route.hint ? <p className="text-xs text-slate-500">مسیر فعلی: <bdi dir="ltr" className="font-mono">{route.hint}</bdi></p> : null}
      </div></details>
    </section>
  );
}

export default function MessengerSettings() {
  const [routes, setRoutes] = useState<ProxyRoute[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  useEffect(() => {
    request<ProxyRoute[]>("/v1/admin/messenger/proxy").then(setRoutes).catch((reason) => setLoadError(reason.message));
  }, []);
  if (!routes) return loadError ? <ErrorBox message={loadError} /> : <Loading />;
  return (
    <div className="w-full min-w-0 space-y-4">
      <div>
        <h1 className="text-2xl font-bold">پیام‌رسان‌ها</h1>
      </div>
      <MessengerNav />
      {routes.map((route) => (
        <ProxyCard key={route.route} route={route}
          onSaved={(saved) => setRoutes(routes.map((item) => (item.route === saved.route ? saved : item)))} />
      ))}
    </div>
  );
}
