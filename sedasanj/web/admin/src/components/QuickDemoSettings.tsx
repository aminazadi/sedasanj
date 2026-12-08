import { PasswordInput } from "@cbi/web-shared/components/PasswordInput";
import { useToast } from "./Toast";
import { useEffect, useRef, useState } from "react";
import { fmt, request } from "../api";
import { ErrorBox, Loading } from "./Widgets";

interface DemoSettings {
  otp_sms_mode: "smsir" | "negin_template" | "negin_text";
  negin_username: string; negin_password_configured: boolean; negin_line: string;
  negin_otp_template: number; negin_otp_text: string;
  enabled: boolean; smsir_api_key_configured: boolean; smsir_api_key_hint: string;
  smsir_base_url: string; smsir_template_id: number; smsir_code_parameter: string;
  otp_ttl_seconds: number; otp_resend_seconds: number; otp_max_attempts: number;
  session_ttl_minutes: number; max_duration_seconds: number;
  max_calls_per_mobile: number; max_total_minutes: number;
  prompt_configured: boolean; prompt_url: string | null;
}
const numericFields: Array<{ key: keyof DemoSettings; label: string; min: number; max: number }> = [
  { key: "otp_ttl_seconds", label: "اعتبار کد تأیید (ثانیه)", min: 60, max: 600 },
  { key: "otp_resend_seconds", label: "فاصله ارسال دوباره (ثانیه)", min: 30, max: 300 },
  { key: "otp_max_attempts", label: "تعداد تلاش مجاز برای کد", min: 1, max: 10 },
  { key: "session_ttl_minutes", label: "اعتبار لینک QR (دقیقه)", min: 5, max: 60 },
  { key: "max_duration_seconds", label: "حداکثر مدت هر ضبط (ثانیه)", min: 10, max: 600 },
  { key: "max_calls_per_mobile", label: "سقف تعداد تست هر موبایل (صفر: فقط سقف دقیقه)", min: 0, max: 100 },
  { key: "max_total_minutes", label: "سقف مجموع دقیقه هر موبایل (صفر: اعتبار اولیه پلن دمو)", min: 0, max: 1000 },
];

function PromptPreview({ src }: { src: string }) {
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");
  const [attempt, setAttempt] = useState(0);
  return <div className="space-y-2" aria-busy={state === "loading"}>
    <div className="flex h-8 items-center gap-1" aria-hidden="true" title="موج نمایشی">
      {Array.from({ length: 48 }, (_, index) => <span key={index} className="admin-audio-wave-bar min-w-0 flex-1 bg-[var(--color-accent)]" style={{ height: `${5 + (index * 17 % 23)}px` }} />)}
    </div>
    <audio key={attempt} controls preload="metadata" src={src} className="w-full" onLoadStart={() => setState("loading")} onLoadedMetadata={() => setState("ready")} onWaiting={() => setState("loading")} onCanPlay={() => setState("ready")} onError={() => setState("error")} />
    {state === "loading" && <p role="status" className="text-xs text-slate-500">در حال آماده‌سازی صدا…</p>}
    {state === "error" && <div role="alert" className="flex flex-wrap items-center gap-2 text-sm text-red-700">دریافت صدا ناموفق بود. اتصال را بررسی کنید و دوباره تلاش کنید. <button type="button" className="btn-ghost" onClick={() => { setState("loading"); setAttempt((value) => value + 1); }}>تلاش دوباره</button></div>}
  </div>;
}

export default function QuickDemoSettings() {
  const [settings, setSettings] = useState<DemoSettings | null>(null);
  const [baseline, setBaseline] = useState<DemoSettings | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const [neginPassword, setNeginPassword] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const notify = useToast();
  const [busy, setBusy] = useState(false);
  const [testMobile, setTestMobile] = useState("");
  const [version, setVersion] = useState(Date.now());
  async function load() {
    setLoadError(null);
    try {
      const value = await request<DemoSettings>("/v1/admin/quick-demo/settings");
      setSettings(value);
      setBaseline(value);
    } catch {
      setLoadError("تنظیمات تست سریع دریافت نشد. دوباره تلاش کنید.");
    }
  }
  useEffect(() => { void load(); }, []);
  async function save(event: React.FormEvent) {
    event.preventDefault(); if (!settings || busy) return;
    setBusy(true);
    try {
      const { smsir_api_key_configured, smsir_api_key_hint, prompt_configured, prompt_url, negin_password_configured, ...values } = settings;
      void smsir_api_key_configured; void smsir_api_key_hint; void prompt_configured; void prompt_url; void negin_password_configured;
      const result = await request<DemoSettings>("/v1/admin/quick-demo/settings", { method: "PATCH",
        body: { ...values, smsir_template_id: values.smsir_template_id || undefined, smsir_api_key: apiKey.trim() || undefined, negin_password: neginPassword || undefined } });
      setSettings(result); setBaseline(result); setApiKey(""); setNeginPassword(""); notify("تنظیمات ذخیره شد.");
    } catch (reason) { notify((reason as Error).message, "error"); } finally { setBusy(false); }
  }
  async function upload() {
    if (!file || busy) return;
    setBusy(true);
    try {
      const body = new FormData(); body.append("file", file);
      const result = await request<DemoSettings>("/v1/admin/quick-demo/prompt", { method: "POST", body });
      setSettings((current) => current ? { ...current, prompt_configured: result.prompt_configured, prompt_url: result.prompt_url } : result);
      setFile(null);
      if (fileInput.current) fileInput.current.value = "";
      setVersion(Date.now()); notify("صدای آغازین ذخیره شد.");
    } catch (reason) { notify((reason as Error).message, "error"); } finally { setBusy(false); }
  }
  const canTestSms = Boolean(baseline && (baseline.otp_sms_mode === "smsir"
    ? baseline.smsir_api_key_configured && baseline.smsir_template_id
    : baseline.negin_username && baseline.negin_password_configured
      && (baseline.otp_sms_mode === "negin_template" || baseline.negin_line)));
  async function testSms(event: React.FormEvent) {
    event.preventDefault();
    if (busy || !testMobile.trim() || !canTestSms) return;
    setBusy(true);
    try { await request("/v1/admin/quick-demo/sms-test", { method: "POST", retry: false, body: { mobile: testMobile } }); notify("سرویس پیامک، درخواست آزمایشی را پذیرفت."); }
    catch (reason) { notify((reason as Error).message, "error"); } finally { setBusy(false); }
  }
  if (!settings) return loadError ? <div className="space-y-3"><ErrorBox message={loadError}/>
    <button className="btn-ghost" type="button" onClick={() => void load()}>تلاش دوباره</button></div> : <Loading/>;
  return <section className="card space-y-6" aria-labelledby="quick-demo-heading">
    <form onSubmit={save} className="space-y-5">
      <h2 id="quick-demo-heading" className="text-lg font-bold">تست سریع و ورود پیامکی</h2>
      <fieldset disabled={busy} className="space-y-5">
      <label className="flex items-center gap-2"><input type="checkbox" checked={settings.enabled} onChange={(e) => setSettings({ ...settings, enabled: e.target.checked })}/>فعال‌بودن تست سریع و ساخت خودکار دمو</label>
      <div className="grid gap-4 md:grid-cols-2">
        <div><label htmlFor="quick-demo-smsir-api-key"><span className="label">کلید API سرویس SMS.ir {settings.smsir_api_key_configured ? `(${settings.smsir_api_key_hint})` : "(تنظیم نشده)"}</span></label><PasswordInput id="quick-demo-smsir-api-key" className="input" dir="ltr" autoComplete="new-password" value={apiKey} onChange={(e) => setApiKey(e.target.value)} placeholder="برای حفظ کلید فعلی خالی بگذارید"/></div>
        <label><span className="label">آدرس سرویس</span><input className="input" type="url" dir="ltr" required value={settings.smsir_base_url} onChange={(e) => setSettings({ ...settings, smsir_base_url: e.target.value })}/></label>
        <label><span className="label">شناسه قالب خدماتی ارسال سریع</span><input className="input" type="number" min={1} value={settings.smsir_template_id || ""} onChange={(e) => setSettings({ ...settings, smsir_template_id: Number(e.target.value) })}/></label>
        <label><span className="label">نام پارامتر کد در قالب</span><input className="input" dir="ltr" required pattern="[A-Za-z][A-Za-z0-9_]{0,49}" value={settings.smsir_code_parameter} onChange={(e) => setSettings({ ...settings, smsir_code_parameter: e.target.value })}/></label>
        <label><span className="label">روش ارسال کد تأیید</span>
          <select className="input" value={settings.otp_sms_mode} onChange={(e) => setSettings({ ...settings, otp_sms_mode: e.target.value as DemoSettings["otp_sms_mode"] })}>
            <option value="smsir">SMS.ir با قالب</option>
            <option value="negin_template">نگین رایانه با قالب</option>
            <option value="negin_text">نگین رایانه با متن آزاد</option>
          </select>
        </label>
        <label><span className="label">نام کاربری نگین رایانه</span><input className="input" dir="ltr" value={settings.negin_username} onChange={(e) => setSettings({ ...settings, negin_username: e.target.value })}/></label>
        <div><label htmlFor="negin-password"><span className="label">رمز وب‌سرویس نگین رایانه</span></label>
          <PasswordInput id="negin-password" className="input" dir="ltr" autoComplete="new-password" value={neginPassword} onChange={(e) => setNeginPassword(e.target.value)} placeholder={settings.negin_password_configured ? "برای حفظ رمز فعلی خالی بگذارید" : ""}/>
        </div>
        <label><span className="label">شماره خط خدماتی نگین رایانه</span><input className="input" dir="ltr" pattern="[0-9]{0,20}" value={settings.negin_line} onChange={(e) => setSettings({ ...settings, negin_line: fmt.latinDigits(e.target.value) })}/></label>
        {settings.otp_sms_mode === "negin_template" && <label><span className="label">اندیس قالب کد تأیید نگین رایانه (از ۰)</span><input className="input" dir="ltr" type="number" min={0} required value={settings.negin_otp_template} onChange={(e) => setSettings({ ...settings, negin_otp_template: Number(e.target.value) })}/></label>}
        {settings.otp_sms_mode === "negin_text" && <label><span className="label">متن کد تأیید (شامل <bdi>{"{CODE}"}</bdi>)</span><textarea className="input" required maxLength={500} value={settings.negin_otp_text} onChange={(e) => setSettings({ ...settings, negin_otp_text: e.target.value })}/></label>}
        {numericFields.map(({ key, label, min, max }) => <label key={key}><span className="label">{label}</span><input className="input" type="number" required min={min} max={max} value={Number(settings[key])} onChange={(e) => setSettings({ ...settings, [key]: Number(e.target.value) })}/></label>)}
      </div>
      <p className="text-xs leading-6 text-slate-500">قالب باید در پنل SMS.ir تأیید شده باشد. نام پارامتر دقیقاً با قالب مطابقت داشته باشد. سقف تست هر موبایل در تمام سازمان‌ها مشترک است؛ لینک‌های فعال هم تا زمان انقضا ظرفیت رزرو می‌کنند.</p>
      <button className="btn" disabled={busy}>{busy ? "در حال انجام…" : "ذخیره تنظیمات تست سریع"}</button>
      </fieldset>
    </form>
    <form className="space-y-3 border-t border-slate-200 pt-5" onSubmit={testSms}>
      <h3 className="font-bold">آزمایش ارسال پیامک</h3>
      <label className="block max-w-xs">
        <span className="label">شماره گیرنده آزمایشی</span>
        <input className="input" type="tel" dir="ltr" required minLength={10} maxLength={32}
          disabled={busy} placeholder="09121234567" value={testMobile}
          onChange={(e) => setTestMobile(fmt.latinDigits(e.target.value))}/>
      </label>
      <button className="btn" disabled={busy || !testMobile.trim() || !canTestSms}>ارسال پیامک تست</button>
      <p className="field-hint">{canTestSms
        ? "آزمایش انجام می‌شود و هزینه یک پیامک دارد."
        : "برای ارسال آزمایشی، کلید API و شناسه قالب را ذخیره کنید."}</p>
    </form>
    <div className="space-y-3 border-t border-slate-200 pt-5"><h3 className="font-bold">صدای آغازین مکالمه</h3><p className="text-sm leading-7 text-slate-500">صدایی بارگذاری کنید که از کاربر بخواهد پس از بوق صحبت کند. بوق به‌صورت خودکار بعد از این فایل پخش می‌شود. حداکثر ۲ دقیقه و ۲۰ مگابایت.</p>
      {baseline?.enabled && settings.prompt_url && <PromptPreview key={version} src={`${settings.prompt_url}?v=${version}`} />}
      {!baseline?.enabled && settings.prompt_configured && <p className="field-hint">پس از فعال‌سازی و ذخیره تست سریع، پیش‌نمایش صدا در دسترس است.</p>}
      <label className="block">
        <span className="label">انتخاب فایل صدای آغازین</span>
        <input ref={fileInput} className="max-w-full" type="file" accept="audio/*" disabled={busy} onChange={(e) => setFile(e.target.files?.[0] || null)}/>
      </label>
      <button className="btn" disabled={busy || !file} onClick={() => void upload()}>بارگذاری صدای آغازین</button>
      {!settings.prompt_configured && <p className="text-sm text-amber-700">برای شروع ضبط کاربران، صدای آغازین را بارگذاری کنید.</p>}
    </div>
  </section>;
}
