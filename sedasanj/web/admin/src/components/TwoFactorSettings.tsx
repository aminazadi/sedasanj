import { PasswordInput } from "@cbi/web-shared/components/PasswordInput";
import { useEffect, useState } from "react";
import { useToast } from "./Toast";
import { ErrorBox } from "./Widgets";
import { ApiError, fmt, request } from "../api";

const endpoint = "/v1/admin/auth/totp";

export default function TwoFactorSettings() {
  const [enabled, setEnabled] = useState<boolean | null>(null);
  const [secret, setSecret] = useState("");
  const [uri, setUri] = useState("");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [loadError, setLoadError] = useState<string | null>(null);
  const notify = useToast();
  const [busy, setBusy] = useState(false);

  async function loadStatus() {
    setLoadError(null);
    try {
      const value = await request<{ enabled: boolean }>(endpoint);
      setEnabled(value.enabled);
    } catch {
      setLoadError("وضعیت ورود دومرحله‌ای دریافت نشد. دوباره تلاش کنید.");
    }
  }

  useEffect(() => { void loadStatus(); }, []);

  async function start() {
    setBusy(true);
    try {
      const result = await request<{ secret: string; uri: string }>(endpoint + "/setup", { method: "POST" });
      setSecret(result.secret); setUri(result.uri);
    } catch (err) { notify((err as Error).message, "error"); }
    finally { setBusy(false); }
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (busy || !/^[0-9]{6}$/.test(code)) return;
    setBusy(true);
    try {
      const result = await request<{ enabled: boolean }>(endpoint + (enabled ? "/disable" : "/enable"), {
        method: "POST", retry: false, body: enabled ? { password, code } : { code },
      });
      notify(result.enabled ? "ورود دومرحله‌ای فعال شد." : "ورود دومرحله‌ای غیرفعال شد.");
      setEnabled(result.enabled); setSecret(""); setUri(""); setCode(""); setPassword("");
    } catch (err) {
      notify(err instanceof ApiError && err.status === 401
        ? enabled ? "گذرواژه و کد فعلی برنامه را بررسی کنید." : "کد نادرست یا منقضی است. کد جدید برنامه را وارد کنید."
        : "وضعیت ورود دومرحله‌ای تغییر نکرد. دوباره تلاش کنید.", "error");
    } finally { setBusy(false); }
  }

  return <section className="card space-y-4 p-5">
    <h2 className="font-bold">ورود دومرحله‌ای با گوگل آتنتیکیتور</h2>
    <ErrorBox message={loadError} />
    {enabled === null ? loadError
      ? <button type="button" className="btn-ghost" onClick={() => void loadStatus()}>تلاش دوباره</button>
      : <p role="status">در حال بارگذاری…</p> : enabled ? <>
      <p>فعال است.</p>
      <form onSubmit={submit} className="space-y-3">
        <label className="label" htmlFor="totp-password">گذرواژه فعلی</label>
        <PasswordInput id="totp-password" autoComplete="current-password" className="input" value={password} onChange={(e) => setPassword(e.target.value)} required />
        <label className="label" htmlFor="totp-code">کد گوگل آتنتیکیتور</label>
        <input id="totp-code" className="input" dir="ltr" inputMode="numeric" pattern="[0-9]{6}" autoComplete="one-time-code" value={code} onChange={(e) => setCode(fmt.latinDigits(e.target.value).replace(/\D/g, "").slice(0, 6))} required />
        <button className="btn" disabled={busy || code.length !== 6 || !password}>{busy ? "در حال تأیید…" : "غیرفعال‌سازی"}</button>
      </form>
    </> : secret ? <>
      <p>در گوگل آتنتیکیتور گزینه افزودن حساب با کلید تنظیم را انتخاب کنید و این کلید را وارد کنید:</p>
      <code className="block break-all rounded bg-slate-100 p-3" dir="ltr">{secret}</code>
      <a href={uri} className="text-brand-600 underline">باز کردن در برنامه آتنتیکیتور</a>
      <form onSubmit={submit} className="space-y-3">
        <label className="label" htmlFor="totp-code">کد شش‌رقمی برنامه</label>
        <input id="totp-code" className="input" dir="ltr" inputMode="numeric" pattern="[0-9]{6}" autoComplete="one-time-code" value={code} onChange={(e) => setCode(fmt.latinDigits(e.target.value).replace(/\D/g, "").slice(0, 6))} required />
        <button className="btn" disabled={busy || code.length !== 6}>{busy ? "در حال تأیید…" : "تأیید و فعال‌سازی"}</button>
        <button type="button" className="btn-ghost ms-2" disabled={busy}
          onClick={() => { setSecret(""); setUri(""); setCode(""); }}>انصراف</button>
      </form>
    </> : <button className="btn" disabled={busy} onClick={start}>فعال‌سازی ورود دومرحله‌ای</button>}
  </section>;
}
