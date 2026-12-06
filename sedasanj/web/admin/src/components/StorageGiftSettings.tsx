import { useEffect, useState, type FormEvent } from "react";
import { ApiError, fmt, request } from "../api";
import { useAuth } from "../auth";
import { useToast } from "./Toast";
import { ErrorBox, Loading } from "./Widgets";

type Gifts = {
  revision: number;
  sedasanj_gib: number;
  jalase_negar_gib: number;
};

const ENDPOINT = "/v1/admin/settings/storage-gifts";
const MAX_GIFT_GIB = Math.floor(Number.MAX_SAFE_INTEGER / 1024 ** 3);

function parseGift(value: string) {
  if (!/^\d+$/.test(value)) return null;
  const amount = Number(value);
  return amount <= MAX_GIFT_GIB ? amount : null;
}

export default function StorageGiftSettings() {
  const { session } = useAuth();
  const notify = useToast();
  const [saved, setSaved] = useState<Gifts | null>(null);
  const [sedasanj, setSedasanj] = useState("");
  const [jalase, setJalase] = useState("");
  const [reason, setReason] = useState("");
  const [password, setPassword] = useState("");
  const [totp, setTotp] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [reload, setReload] = useState(0);
  const [conflict, setConflict] = useState(false);
  const isAdmin = session?.role === "super_admin";

  function apply(settings: Gifts) {
    setSaved(settings);
    setSedasanj(String(settings.sedasanj_gib));
    setJalase(String(settings.jalase_negar_gib));
  }

  useEffect(() => {
    if (!isAdmin) return;
    let active = true;
    setError(null);
    setConflict(false);
    setSaved(null);
    request<Gifts>(ENDPOINT).then((settings) => {
      if (active) apply(settings);
    }).catch(() => {
      if (active) setError("فضای هدیه خوانده نشد. دوباره تلاش کنید.");
    });
    return () => { active = false; };
  }, [isAdmin, reload]);

  const sedasanjGib = parseGift(sedasanj);
  const jalaseGib = parseGift(jalase);
  const dirty = saved && (sedasanjGib !== saved.sedasanj_gib || jalaseGib !== saved.jalase_negar_gib);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!saved || !dirty || busy || conflict || sedasanjGib === null || jalaseGib === null) return;
    setBusy(true);
    setError(null);
    try {
      const settings = await request<Gifts>(ENDPOINT, {
        method: "PUT",
        retry: false,
        body: {
          settings: { revision: saved.revision, sedasanj_gib: sedasanjGib, jalase_negar_gib: jalaseGib },
          reason: reason.trim(),
          current_password: password,
          totp_code: totp || null,
        },
      });
      apply(settings);
      setReason("");
      notify("فضای هدیه ذخیره شد.");
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 409) {
        setConflict(true);
        setError("تنظیمات تغییر کرده است. آخرین مقادیر را بخوانید و دوباره ویرایش کنید.");
      } else {
        setError(failure instanceof ApiError ? failure.message : "ذخیره انجام نشد. اتصال را بررسی کنید.");
      }
    } finally {
      setPassword("");
      setTotp("");
      setBusy(false);
    }
  }

  if (!isAdmin) return <ErrorBox message="برای تنظیم فضای هدیه با حساب مدیر کل وارد شوید." />;

  return (
    <section className="card space-y-4 rounded-none" aria-labelledby="storage-gifts-heading">
      <div>
        <h2 id="storage-gifts-heading" className="font-bold">فضای هدیه</h2>
        <p className="mt-1 text-sm text-slate-500">این مقدار در گزارش مصرف نمایش داده می‌شود. سهمیه و حذف خودکار در مرحلهٔ مشاهده‌ای اعمال نمی‌شوند.</p>
      </div>
      <ErrorBox message={error} />
      {((!saved && error) || conflict) && (
        <button type="button" className="btn-ghost rounded-none" onClick={() => setReload((count) => count + 1)}>
          دریافت آخرین تنظیمات
        </button>
      )}
      {!saved && !error && <Loading />}
      {saved && (
        <form onSubmit={save}>
          <fieldset disabled={busy || conflict} className="space-y-4">
            <div className="grid gap-3 md:grid-cols-2">
              <label className="block">
                <span className="label">هر سازمان صداسنج (گیبی‌بایت)</span>
                <input required className="input rounded-none" dir="ltr" inputMode="numeric" value={sedasanj}
                  onChange={(event) => setSedasanj(fmt.latinDigits(event.target.value))} />
              </label>
              <label className="block">
                <span className="label">هر حساب شخصی جلسه‌نگار (گیبی‌بایت)</span>
                <input required className="input rounded-none" dir="ltr" inputMode="numeric" value={jalase}
                  onChange={(event) => setJalase(fmt.latinDigits(event.target.value))} />
              </label>
            </div>
            {(sedasanjGib === null || jalaseGib === null) && (
              <p className="field-hint">حجم را به‌صورت عدد صحیح از صفر تا {fmt.int(MAX_GIFT_GIB)} وارد کنید.</p>
            )}
            <label className="block">
              <span className="label">دلیل تغییر</span>
              <input required className="input rounded-none" value={reason} maxLength={240}
                onChange={(event) => setReason(event.target.value)} />
            </label>
            <div className="grid gap-3 md:grid-cols-2">
              <label className="block">
                <span className="label">گذرواژهٔ فعلی مدیر</span>
                <input required className="input rounded-none" type="password" autoComplete="current-password"
                  value={password} maxLength={128} onChange={(event) => setPassword(event.target.value)} />
              </label>
              <label className="block">
                <span className="label">کد دومرحله‌ای (در صورت فعال بودن)</span>
                <input className="input rounded-none" dir="ltr" inputMode="numeric" autoComplete="one-time-code"
                  pattern="[0-9]{6}" value={totp} onChange={(event) => setTotp(fmt.latinDigits(event.target.value).replace(/\D/g, "").slice(0, 6))} />
              </label>
            </div>
            <button type="submit" className="btn rounded-none" disabled={!dirty || !password || reason.trim().length < 3 || sedasanjGib === null || jalaseGib === null}>
              {busy ? "در حال ذخیره…" : "ذخیرهٔ فضای هدیه"}
            </button>
          </fieldset>
        </form>
      )}
    </section>
  );
}
