import { PasswordInput } from "@cbi/web-shared/components/PasswordInput";
import { useToast } from "./Toast";
import { useEffect, useState } from "react";
import { ApiError, fmt, request } from "../api";
import { useAuth } from "../auth";
import { ErrorBox, Loading } from "./Widgets";

type Slots = { head: string; body: string };
type Settings = { public: Slots; customer: Slots };

export default function SiteScriptsSettings() {
  const { session } = useAuth();
  const [value, setValue] = useState<Settings | null>(null);
  const [baseline, setBaseline] = useState<Settings | null>(null);
  const [password, setPassword] = useState("");
  const [totp, setTotp] = useState("");
  const [loadError, setLoadError] = useState<string | null>(null);
  const notify = useToast();
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (session?.role !== "super_admin") return;
    request<Settings>("/v1/admin/site-scripts").then((saved) => { setValue(saved); setBaseline(saved); }).catch(() => setLoadError("دریافت اسکریپت‌ها انجام نشد. صفحه را تازه کنید."));
  }, [session?.role]);
  if (session?.role !== "super_admin") return <ErrorBox message="برای مدیریت اسکریپت‌ها با حساب مدیر کل وارد شوید." />;
  async function save(event: React.FormEvent) {
    event.preventDefault();
    if (!value || busy) return;
    setBusy(true);
    try {
      const saved = await request<Settings>("/v1/admin/site-scripts", { method: "PUT", retry: false, body: { ...value, current_password: password, totp_code: totp || null } });
      setValue(saved); setBaseline(saved); setPassword(""); setTotp("");
      notify("اسکریپت‌ها ذخیره شدند. صفحات مقصد را دوباره بارگذاری کنید.");
    } catch (reason) {
      notify(reason instanceof ApiError && reason.status === 401
        ? "ذخیره انجام نشد. رمز عبور و کد فعلی برنامه دومرحله‌ای را بررسی کنید."
        : reason instanceof ApiError && reason.status < 500
          ? "اسکریپت ذخیره نشد. تگ‌ها را کامل کنید و نشانی HTTPS یا مسیر داخلی معتبر وارد کنید."
          : "ارتباط با سرور برقرار نشد. پس از بررسی اتصال دوباره ذخیره کنید.");
    } finally { setBusy(false); }
  }
  const dirty = JSON.stringify(value) !== JSON.stringify(baseline);
  return <section className="card space-y-4" aria-labelledby="site-scripts-heading">
    <div><h2 id="site-scripts-heading" className="text-lg font-bold">اسکریپت‌های صفحات</h2><p className="mt-2 text-sm leading-7 text-slate-500">کد ابزارهای آمار، پشتیبانی و سرویس‌های دیگر را برای صفحات عمومی و پنل مشتری جداگانه وارد کنید. این کدها به صفحه و اطلاعات قابل مشاهده مشتری دسترسی دارند؛ فقط کد سرویس مورد اعتماد را قرار دهید. این کدها در پنل ادمین اجرا نمی‌شوند.</p></div>
    <ErrorBox message={loadError} />
    {!value && !loadError && <Loading />}
    {value && <form onSubmit={save} className="space-y-5"><fieldset disabled={busy} className="space-y-5">
      {([ ["public", "صفحات عمومی"], ["customer", "پنل مشتری"] ] as const).map(([scope, title]) => <div key={scope} className="space-y-3"><h3 className="font-bold">{title}</h3>{(["head", "body"] as const).map(slot => <label key={slot} className="block"><span className="label">{slot === "head" ? "داخل head" : "انتهای body"}</span><textarea className="input min-h-48 font-mono text-left" dir="ltr" spellCheck={false} maxLength={100000} value={value[scope][slot]} placeholder={'<script src="https://example.com/widget.js"></script>'} onChange={event => setValue({ ...value, [scope]: { ...value[scope], [slot]: event.target.value } })} /></label>)}</div>)}
      <p className="text-xs leading-6 text-slate-500">کد را همراه تگ script وارد کنید. برای حذف، فیلد را خالی و ذخیره کنید. اجرا پس از تشخیص وضعیت ورود انجام می‌شود و در جابه‌جایی بین صفحات همان بخش تکرار نمی‌شود. هنگام ورود یا خروج، صفحه برای جداسازی اسکریپت‌های دو بخش دوباره بارگذاری می‌شود. کدهای نیازمند اجرای هم‌زمان با تجزیه اولیه HTML یا document.write پشتیبانی نمی‌شوند.</p>
      <div className="block"><label htmlFor="site-scripts-current-password"><span className="label">رمز عبور مدیر کل</span></label><PasswordInput id="site-scripts-current-password" required autoComplete="current-password" className="input" value={password} onChange={e => setPassword(e.target.value)} /></div>
      <label className="block"><span className="label">کد دومرحله‌ای (در صورت فعال بودن)</span><input className="input" inputMode="numeric" autoComplete="one-time-code" dir="ltr" pattern="[0-9]{6}" value={totp} onChange={e => setTotp(fmt.latinDigits(e.target.value).replace(/\D/g, "").slice(0, 6))} /></label>
      <button className="btn" disabled={busy || !dirty || !password}>{busy ? "در حال ذخیره…" : "ذخیره اسکریپت‌ها"}</button>
      {dirty && <p className="field-hint">تغییرات ذخیره‌نشده</p>}
    </fieldset></form>}
  </section>;
}
