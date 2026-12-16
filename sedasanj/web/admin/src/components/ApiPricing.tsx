import { PasswordInput } from "@cbi/web-shared/components/PasswordInput";
import { useEffect, useState } from "react";
import { fmt, request } from "../api";
import { useToast } from "./Toast";

type Rate = { mode: string; price: number };

export default function ApiPricing({ tenant }: { tenant?: string }) {
  const path = "/v1/admin/api-pricing" + (tenant ? "?tenant_id=" + tenant : "");
  const [rate, setRate] = useState<Rate>();
  const [password, setPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const notify = useToast();
  useEffect(() => {
    request<Rate>(path).then(setRate).catch(e => setError(e.message));
  }, [path]);
  if (!rate) return error ? <p>{error}</p> : null;
  return <form className="card grid gap-3 md:grid-cols-2" onSubmit={async e => {
    e.preventDefault();
    setBusy(true);
    try {
      setRate(await request<Rate>(path, { method: "PUT", body: {
        ...rate, current_password: password, totp_code: fmt.latinDigits(otp) || null
      }}));
      notify("تعرفه ذخیره شد.");
    } catch (reason) { notify((reason as Error).message, "error"); }
    finally { setPassword(""); setOtp(""); setBusy(false); }
  }}>
    <h2 className="font-bold md:col-span-2">تعرفه {tenant ? "سازمان" : "عمومی"} برای درخواست‌های API</h2>
    <p className="text-sm md:col-span-2">هر درخواست موفق اتصال و CRM از اعتبار پیش‌خریدی کسر می‌شود. هر بازه صوتی یک درخواست است. {tenant ? "معافیت تا تغییر بعدی ادامه دارد." : "فقط سازمان‌های تابع تعرفه عمومی تغییر می‌کنند."}</p>
    <label>روش محاسبه
      <select className="input" value={rate.mode} onChange={e => setRate({mode:e.target.value,price:0})}>
        {tenant && <option value="inherit">تعرفه عمومی</option>}
        <option value="custom">پرداخت به‌ازای درخواست</option>
        <option value="free">رایگان</option>
        {tenant && <option value="paid">قبلاً پرداخت شده</option>}
      </select>
    </label>
    {rate.mode === "custom" ? <label>تومان برای هر درخواست
      <input className="input" required inputMode="numeric" pattern="[1-9][0-9]*" value={rate.price || ""}
        onChange={e => { const v = fmt.latinDigits(e.target.value); if (/^\d*$/.test(v) && Number(v)<=100000000) setRate({...rate,price:Number(v)}); }}/>
    </label> : <span>{rate.mode === "inherit" ? "طبق تنظیمات تجاری" : "بدون کسر اعتبار"}</span>}
    <label>رمز فعلی مدیر<PasswordInput className="input" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)}/></label>
    <label>کد دومرحله‌ای در صورت فعال بودن<input className="input" value={otp} onChange={e => setOtp(e.target.value)}/></label>
    <button className="btn" disabled={busy}>ذخیره تعرفه API</button>
  </form>;
}
