import { useEffect, useState } from "react";
import { ApiError, fmt, request } from "../api";
import { ErrorBox, Loading } from "./Widgets";
import { defaultFooter, type SiteContactSettingsValue } from "../../../shared/lib/siteFooter";
import FooterSettingsEditor from "./FooterSettingsEditor";

export default function SiteContactSettings() {
  const [value, setValue] = useState<SiteContactSettingsValue | null>(null);
  const [baseline, setBaseline] = useState<SiteContactSettingsValue | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    request<SiteContactSettingsValue>("/v1/admin/site-contact-settings")
      .then((settings) => {
        const loaded = { ...settings, footer: settings.footer ?? defaultFooter, phone: fmt.digits(settings.phone) };
        setValue(loaded);
        setBaseline(loaded);
      })
      .catch((reason) => setError(reason.message));
  }, []);

  async function save(event: React.FormEvent) {
    event.preventDefault();
    if (!value || busy) return;
    setBusy(true);
    setError(null);
    setNotice("");
    try {
      const saved = await request<SiteContactSettingsValue>("/v1/admin/site-contact-settings", {
        method: "PATCH",
        body: { ...value, phone: fmt.latinDigits(value.phone) },
      });
      const normalized = { ...saved, footer: saved.footer ?? defaultFooter, phone: fmt.digits(saved.phone) };
      setValue(normalized);
      setBaseline(normalized);
      setNotice("تنظیمات سایت ذخیره شد.");
    } catch (reason) {
      setError(reason instanceof ApiError && reason.code === "invalid_request"
        ? "اطلاعات فوتر معتبر نیست. عنوان، تعداد و نشانی لینک‌ها و طول متن‌ها را بررسی کنید. نشانی شبکه‌های اجتماعی باید با https:// شروع شود. سپس دوباره ذخیره کنید."
        : (reason as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (!value) return error ? <ErrorBox message={error} /> : <Loading />;

  const dirty = JSON.stringify(value) !== JSON.stringify(baseline);
  return <section aria-labelledby="site-contact-heading" className="card space-y-5">
    <div><h2 id="site-contact-heading" className="text-lg font-bold">فوتر صفحات عمومی</h2><p className="mt-1 text-sm text-slate-500">متن‌ها، لینک‌ها، شماره تماس و نمادهای اعتماد فوتر تمام صفحات عمومی را مدیریت کنید.</p></div>
    <ErrorBox message={error}/>
    {notice && <p className="text-sm text-emerald-700" role="status">{notice}</p>}
    <form className="space-y-5" onSubmit={save}>
      <fieldset disabled={busy} className="space-y-5">
        <label className="block"><span className="label">شماره تماس فوتر</span><input className="input" type="tel" inputMode="tel" dir="ltr" required minLength={10} maxLength={15} value={value.phone} onChange={(event) => setValue({ ...value, phone: fmt.digits(fmt.latinDigits(event.target.value).replace(/\D/g, "")) })}/></label>
        <label className="block"><span className="label">کد HTML نمادهای اعتماد</span><textarea className="input min-h-48 font-mono text-left" dir="ltr" spellCheck={false} maxLength={20000} value={value.trust_html} onChange={(event) => setValue({ ...value, trust_html: event.target.value })} placeholder="کد HTML نمادهای اعتماد را اینجا قرار دهید"/></label>
        <p className="text-xs leading-6 text-slate-500">محتوای نماد در صفحات عمومی داخل قاب ایزوله نمایش داده می‌شود و به بخش‌های دیگر سایت دسترسی ندارد.</p>
        <FooterSettingsEditor value={value.footer} onChange={(footer) => setValue({ ...value, footer })}/>
        <div className="flex flex-wrap items-center gap-3">
          <button className="btn" disabled={busy || !dirty}>{busy ? "در حال ذخیره…" : "ذخیره تنظیمات سایت"}</button>
          {dirty && <span className="field-hint">تغییرات ذخیره‌نشده</span>}
        </div>
      </fieldset>
    </form>
  </section>;
}
