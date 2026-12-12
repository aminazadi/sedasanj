import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { socialLabels } from "@cbi/web-shared/components/SocialAuth";
import type { Provider, Surface } from "@cbi/web-shared/components/SocialAuth";
import { request } from "../api";
import { useAuth } from "../auth";

type Config = { client_id: string; surfaces: Surface[]; configured: boolean; callback?: string };
type Email = { sender: string; configured: boolean };
type ProxyRoute = {
  route: "telegram" | "iran"; label: string; platform: "telegram" | "bale"; enabled: boolean;
  scheme: string; host: string; port: number | null; username: string; has_password: boolean;
  configured: boolean; usable: boolean; hint: string;
};
type Settings = { providers: Record<Provider, Config>; email: Email; proxy: ProxyRoute[] };
const path = "/v1/admin/social-auth";
const surfaces: Record<Surface, string> = {
  customer: "ورود پنل سازمانی", signup: "ثبت‌نام پنل سازمانی", quick_demo: "تست سریع صدا‌سنج", jalase: "جلسه‌نگار", staff: "ادمین",
};

export default function SocialAuthSettings() {
  const { session } = useAuth();
  const [values, setValues] = useState<Settings>();
  const [message, setMessage] = useState("");
  useEffect(() => {
    if (session?.role !== "super_admin") return;
    void request<Settings>(path).then(setValues).catch(error => setMessage(error.message));
  }, [session?.role]);
  if (session?.role !== "super_admin") return <p>مدیریت سرویس‌های ورود در دسترس مدیر ارشد است.</p>;
  if (!values) return <p role="status">{message || "در حال دریافت تنظیمات…"}</p>;

  return <section className="space-y-4" dir="rtl">
    <h2 className="font-bold">ورود اجتماعی</h2>
    <div className="grid gap-4 lg:grid-cols-2">
      {(Object.keys(socialLabels) as Provider[]).map(provider => <ProviderForm key={provider}
        provider={provider} initial={values.providers[provider]} />)}
    </div>
    <h2 className="font-bold">مسیر پروکسی ورود اجتماعی</h2>
    <p className="text-sm">این مسیر مستقل از پروکسی پیام‌رسان‌هاست. اگر سرور به سرویس‌های ورود دسترسی مستقیم ندارد، پروکسی هر مسیر را اینجا تنظیم کنید.</p>
    <div className="grid gap-4 lg:grid-cols-2">
      {values.proxy.map(route => <ProxyForm key={route.route} initial={route} />)}
    </div>
    <EmailForm initial={values.email} />
  </section>;
}

function ProviderForm({ provider, initial }: { provider: Provider; initial: Config }) {
  const [value, setValue] = useState(initial);
  return <ConfigForm title={socialLabels[provider]} route={provider} configured={value.configured}
    secretLabel={provider === "bale" ? "توکن بازو" : "Client Secret"}
    values={{ client_id: value.client_id, surfaces: value.surfaces }}
    onSave={() => setValue(current => ({ ...current, configured: true }))}>
    <label className="block"><span className="label">{provider === "bale" ? "نام کاربری بازوی بله" : "Client ID"}</span>
      <input className="input" dir="ltr" value={value.client_id} onChange={event => setValue({ ...value, client_id: event.target.value })} />
    </label>
    {value.callback && <label className="block"><span className="label">آدرس بازگشت</span>
      <input className="input" dir="ltr" readOnly value={value.callback} onFocus={event => event.target.select()} />
    </label>}
    <ProviderCheck provider={provider} configured={value.configured} />
    {provider === "bale" && <p className="text-sm">بازوی اختصاصی بدون وب‌هوک وارد کنید. پیش از فعال‌سازی، ورود را با حساب آزمایشی بله بررسی کنید.</p>}
    {provider === "bazaar" && <p className="text-sm">آدرس بازگشت بالا را در بخش «ورود با بازار» پنل توسعه‌دهندگان بازار ثبت کنید، وگرنه بازار درخواست را رد می‌کند.</p>}
    <fieldset className="grid grid-cols-2 gap-3">
      <legend className="label">فرم‌های فعال</legend>
      {(Object.keys(surfaces) as Surface[]).map(surface => <label key={surface} className="flex items-center gap-2 text-sm">
        <input type="checkbox" checked={value.surfaces.includes(surface)} onChange={event => {
          setValue({ ...value, surfaces: event.target.checked ? [...value.surfaces, surface] : value.surfaces.filter(item => item !== surface) });
        }} />
        {surfaces[surface]}
      </label>)}
    </fieldset>
  </ConfigForm>;
}

function ProviderCheck({ provider, configured }: { provider: Provider; configured: boolean }) {
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  async function check() {
    setBusy(true);
    setMessage("");
    try {
      await request(`${path}/${provider}/test`, { method: "POST", retry: false });
      setMessage(provider === "bale" ? "بازو پاسخ داد." : "سرور سرویس در دسترس است. ورود آزمایشی را از فرم انجام دهید.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "آزمایش انجام نشد. دوباره تلاش کنید.");
    } finally { setBusy(false); }
  }
  return <div>
    <button className="btn-secondary" type="button" disabled={busy || !configured} onClick={() => void check()}>
      {busy ? "در حال آزمایش…" : "بررسی دسترسی سرویس"}
    </button>
    {message && <p role="status">{message}</p>}
  </div>;
}

function ProxyForm({ initial }: { initial: ProxyRoute }) {
  const [value, setValue] = useState(initial);
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      const saved = await request<ProxyRoute>(`${path}/proxy/${value.route}`, { method: "PUT", retry: false,
        body: { enabled: value.enabled, scheme: value.scheme, host: value.host, port: value.port || undefined,
          username: value.username, password: password || undefined } });
      setValue(saved);
      setPassword("");
      setMessage("مسیر پروکسی ذخیره شد.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "ذخیره انجام نشد. دوباره تلاش کنید.");
    } finally { setBusy(false); }
  }
  async function test() {
    setBusy(true);
    setMessage("");
    try {
      const result = await request<{ ok: boolean; detail: string; latency_ms: number }>(
        `${path}/proxy/${value.route}/test`, { method: "POST", retry: false, body: { platform: value.platform } });
      setMessage(result.ok ? `اتصال برقرار است (${result.latency_ms} میلی‌ثانیه).` : result.detail);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "آزمایش انجام نشد. دوباره تلاش کنید.");
    } finally { setBusy(false); }
  }
  return <form className="card space-y-3" onSubmit={save}>
    <h3 className="font-semibold">{value.label}</h3>
    <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={value.enabled}
      onChange={event => setValue({ ...value, enabled: event.target.checked })} />فعال باشد</label>
    <div className="grid grid-cols-2 gap-3">
      <label><span className="label">نوع پروکسی</span>
        <select className="input" dir="ltr" value={value.scheme}
          onChange={event => setValue({ ...value, scheme: event.target.value })}>
          {["socks5", "socks5h", "http", "https"].map(scheme => <option key={scheme} value={scheme}>{scheme}</option>)}
        </select></label>
      <label><span className="label">پورت</span>
        <input className="input" dir="ltr" inputMode="numeric" value={value.port ?? ""}
          onChange={event => setValue({ ...value, port: event.target.value ? Number(event.target.value) : null })} /></label>
    </div>
    <label className="block"><span className="label">آدرس سرور پروکسی</span>
      <input className="input" dir="ltr" value={value.host} placeholder="proxy.example.com"
        onChange={event => setValue({ ...value, host: event.target.value })} /></label>
    <div className="grid grid-cols-2 gap-3">
      <label><span className="label">نام کاربری</span>
        <input className="input" dir="ltr" value={value.username}
          onChange={event => setValue({ ...value, username: event.target.value })} /></label>
      <label><span className="label">گذرواژه</span>
        <input className="input" dir="ltr" type="password" autoComplete="new-password" value={password}
          placeholder={value.has_password ? "ذخیره شده" : "بدون گذرواژه"}
          onChange={event => setPassword(event.target.value)} /></label>
    </div>
    <div className="flex flex-wrap gap-2">
      <button className="btn" disabled={busy}>{busy ? "در حال ذخیره…" : "ذخیره مسیر"}</button>
      <button className="btn-secondary" type="button" disabled={busy || !value.usable} onClick={() => void test()}>آزمایش اتصال</button>
    </div>
    {value.hint && <p className="text-sm" dir="ltr">{value.hint}</p>}
    {message && <p role="status">{message}</p>}
  </form>;
}

function EmailForm({ initial }: { initial: Email }) {
  const [value, setValue] = useState(initial);
  return <ConfigForm title="ارسال کد تأیید ایمیل" route="email" secretLabel="نشانی SMTP با TLS"
    configured={value.configured} secretKey="smtp_url" values={{ sender: value.sender }}
    onSave={() => setValue(current => ({ ...current, configured: true }))}>
    <label><span className="label">ایمیل فرستنده</span><input className="input" dir="ltr" type="email"
      required value={value.sender} onChange={event => setValue({ ...value, sender: event.target.value })} /></label>
  </ConfigForm>;
}

function ConfigForm({ title, route, secretLabel, secretKey = "secret", configured, values, onSave, children }: {
  title: string; route: string; secretLabel: string; secretKey?: string; configured: boolean;
  values: object; onSave: () => void; children: React.ReactNode;
}) {
  const [secret, setSecret] = useState("");
  const [password, setPassword] = useState("");
  const [totp, setTotp] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      await request(`${path}/${route}`, { method: "PUT", retry: false,
        body: { ...values, [secretKey]: secret || undefined, password, totp: totp || undefined },
      });
      if (secret) onSave();
      setSecret("");
      setMessage("تنظیمات ذخیره شد.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "ذخیره انجام نشد. دوباره تلاش کنید.");
    } finally {
      setBusy(false);
      setPassword("");
      setTotp("");
    }
  }
  return <form className="card space-y-3" onSubmit={submit}>
    <h3 className="font-semibold">{title}</h3>
    {children}
    <label className="block"><span className="label">{secretLabel}</span>
      <input className="input" dir="ltr" type="password" autoComplete="new-password" value={secret}
        placeholder={configured ? "ذخیره شده، برای تغییر مقدار جدید وارد کنید" : "تنظیم نشده"}
        onChange={event => setSecret(event.target.value)} />
    </label>
    <div className="grid gap-3 sm:grid-cols-2">
      <label><span className="label">گذرواژهٔ مدیر</span><input required className="input" dir="ltr" type="password"
        autoComplete="current-password" value={password} onChange={event => setPassword(event.target.value)} /></label>
      <label><span className="label">کد دومرحله‌ای (در صورت فعال بودن)</span><input className="input" dir="ltr"
        inputMode="numeric" pattern="[0-9]{6}" value={totp} onChange={event => setTotp(event.target.value)} /></label>
    </div>
    {message && <p role="status">{message}</p>}
    <button className="btn" disabled={busy}>{busy ? "در حال ذخیره…" : "ذخیره تنظیمات"}</button>
  </form>;
}
