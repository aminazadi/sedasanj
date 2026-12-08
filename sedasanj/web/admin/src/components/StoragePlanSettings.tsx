import { useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { useResource } from "@cbi/web-shared/lib/useResource";
import { fmt, request } from "../api";
import { useAuth } from "../auth";
import { useSensitiveAction } from "./SensitiveActionDialog";
import { useToast } from "./Toast";
import { ErrorBox, Loading } from "./Widgets";

type Product = "sedasanj" | "jalase_negar";
type Status = "draft" | "published" | "retired";
type Fields = { code: string; name: string; capacity_gib: string; price_toman: string; term_days: string; retention_days: string; time: string; web_enabled: boolean };
type Plan = {
  id: string; code: string; name: string; revision: number; status: Status;
  capacity_gib: number; price_toman: number; term_days: number;
  retention_days: number | null; delete_minute: number | null; web_enabled: boolean;
};

const empty: Fields = { code: "", name: "", capacity_gib: "", price_toman: "", term_days: "30", retention_days: "", time: "03:00", web_enabled: true };
const labels: Record<Status, string> = { draft: "پیش‌نویس", published: "منتشرشده", retired: "بازنشسته" };
const fields = [
  ["code", "کد پلن"], ["name", "نام پلن"], ["capacity_gib", "ظرفیت اضافه (گیبی‌بایت)"],
  ["price_toman", "قیمت (تومان)"], ["term_days", "اعتبار خرید (روز)"],
] as const;
const endpoint = "/v1/admin/storage/plans";

function clock(minute: number | null) {
  if (minute === null) return "03:00";
  return `${String(Math.floor(minute / 60)).padStart(2, "0")}:${String(minute % 60).padStart(2, "0")}`;
}

export default function StoragePlanSettings() {
  const { session } = useAuth();
  if (session?.role !== "super_admin") return <ErrorBox message="برای تنظیم پلن‌های فضا با حساب مدیر کل وارد شوید." />;
  return <Catalog />;
}

function Catalog() {
  const [params, setParams] = useSearchParams();
  const product: Product = params.get("storage_product") === "jalase_negar" ? "jalase_negar" : "sedasanj";
  const status = params.get("storage_status") ?? "";
  const offset = Math.max(0, Number.parseInt(params.get("storage_offset") ?? "0", 10) || 0);
  const [values, setValues] = useState(empty);
  const [action, setAction] = useState<{ plan: Plan; kind: "publish" | "retire" } | null>(null);
  const [reason, setReason] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [ask, dialog] = useSensitiveAction();
  const notify = useToast();
  const list = useResource((signal) => request<Plan[]>(`${endpoint}?product=${product}&offset=${offset}${status in labels ? `&status=${status}` : ""}`, { signal }), [product, status, offset]);

  function filter(key: string, value: string) {
    setParams((current) => {
      const next = new URLSearchParams(current);
      if (key !== "storage_offset") next.delete("storage_offset");
      if (value) next.set(key, value);
      else next.delete(key);
      return next;
    });
    setAction(null);
    if (key === "storage_product") setValues(empty);
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const [hour, minute] = values.time.split(":").map(Number);
    setSaving(true); setError(null);
    try {
      await request(endpoint, { method: "POST", body: {
        product, code: values.code.trim(), name: values.name.trim(),
        capacity_gib: Number(values.capacity_gib), price_toman: Number(values.price_toman),
        term_days: Number(values.term_days), retention_days: values.retention_days ? Number(values.retention_days) : null,
        delete_minute: values.retention_days ? hour * 60 + minute : null,
        web_enabled: product === "sedasanj" || values.web_enabled,
      } });
      setValues(empty); list.reload(); notify("پیش‌نویس پلن ذخیره شد.");
    } catch (failure) { setError((failure as Error).message); }
    finally { setSaving(false); }
  }

  async function transition(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!action || saving) return;
    const proof = await ask(`تأیید تغییر وضعیت ${action.plan.name}`);
    if (!proof) return;
    setSaving(true); setError(null);
    try {
      await request(`${endpoint}/${action.plan.id}/transition`, {
        method: "POST", retry: false, body: { ...proof, action: action.kind, reason: reason.trim() },
      });
      setAction(null); setReason(""); list.reload(); notify("وضعیت پلن ذخیره شد.");
    } catch (failure) { setError((failure as Error).message); }
    finally { setSaving(false); }
  }

  return <section className="card space-y-4 rounded-none">
    <h2 className="font-bold">پلن‌های ذخیره‌سازی</h2>
    <ErrorBox message={error || list.error} />
    <div className="grid gap-3 sm:grid-cols-2">
      <label className="block"><span className="label">محصول</span><select className="input rounded-none" value={product} onChange={(e) => filter("storage_product", e.target.value)}>
        <option value="sedasanj">صداسنج</option><option value="jalase_negar">جلسه‌نگار شخصی</option>
      </select></label>
      <label className="block"><span className="label">وضعیت</span><select className="input rounded-none" value={status in labels ? status : ""} onChange={(e) => filter("storage_status", e.target.value)}>
        <option value="">همه</option>{Object.entries(labels).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
      </select></label>
    </div>
    <form onSubmit={save} className="space-y-3" aria-label="پیش‌نویس پلن فضا">
      <fieldset disabled={saving} className="grid gap-3 sm:grid-cols-2">
        {fields.map(([id, label]) => <label key={id} className="block"><span className="label">{label}</span>
          <input required className="input rounded-none" value={values[id]} dir={id === "name" ? "rtl" : "ltr"}
            inputMode={id === "code" || id === "name" ? "text" : "numeric"}
            pattern={id === "code" ? "[a-z0-9][a-z0-9_\\-]{1,31}" : id === "name" ? undefined : "[0-9]+"}
            onChange={(e) => setValues({ ...values, [id]: id === "name" ? e.target.value : fmt.latinDigits(e.target.value) })} />
        </label>)}
        <label className="block"><span className="label">نگهداشت صوت (روز، خالی = حذف خودکار خاموش)</span>
          <input className="input rounded-none" dir="ltr" inputMode="numeric" pattern="[0-9]+" value={values.retention_days}
            onChange={(e) => setValues({ ...values, retention_days: fmt.latinDigits(e.target.value) })} />
        </label>
        {product === "jalase_negar" && <label className="flex items-center gap-2">
          <input type="checkbox" checked={values.web_enabled} onChange={(e) => setValues({ ...values, web_enabled: e.target.checked })} />
          فروش مستقیم از درگاه وب
        </label>}
        <label className="block"><span className="label">ساعت محلی حذف</span>
          <input className="input rounded-none" type="time" required={Boolean(values.retention_days)} disabled={!values.retention_days}
            value={values.time} onChange={(e) => setValues({ ...values, time: e.target.value })} />
        </label>
      </fieldset>
      <button type="submit" className="btn rounded-none" disabled={saving}>ذخیرهٔ پیش‌نویس</button>
    </form>
    {list.loading ? <Loading /> : <div className="overflow-x-auto"><table className="table">
      <thead><tr><th>پلن و نسخه</th><th>ظرفیت</th><th>قیمت</th><th>اعتبار</th><th>نگهداشت و حذف</th><th>وضعیت</th><th>اقدام</th></tr></thead>
      <tbody>{list.data?.map((row) => <tr key={row.id}>
        <td>{row.name} · {fmt.int(row.revision)} <bdi>{row.code}</bdi></td><td>{fmt.int(row.capacity_gib)} گیبی‌بایت</td>
        <td>{fmt.int(row.price_toman)} تومان</td><td>{fmt.int(row.term_days)} روز</td>
        <td>{row.retention_days ? `${fmt.int(row.retention_days)} روز · ${fmt.digits(clock(row.delete_minute))}` : "حذف خاموش"}</td>
        <td>{labels[row.status]}{!row.web_enabled && " · فروشگاهی"}</td><td>
          <button type="button" className="btn-ghost rounded-none" onClick={() => setValues({
            code: row.code, name: row.name, capacity_gib: String(row.capacity_gib), price_toman: String(row.price_toman),
            term_days: String(row.term_days), retention_days: row.retention_days ? String(row.retention_days) : "", time: clock(row.delete_minute), web_enabled: row.web_enabled,
          })}>ساخت نسخهٔ بعد</button>
          {row.status !== "retired" && <button type="button" className="btn-ghost rounded-none" onClick={() => {
            setReason(""); setAction({ plan: row, kind: row.status === "draft" ? "publish" : "retire" });
          }}>{row.status === "draft" ? "انتشار" : "بازنشستگی"}</button>}
        </td>
      </tr>)}</tbody>
    </table></div>}
    {offset > 0 && <button type="button" className="btn-ghost rounded-none" onClick={() => filter("storage_offset", String(Math.max(0, offset - 50)))}>صفحهٔ قبل</button>}
    {list.data?.length === 50 && <button type="button" className="btn-ghost rounded-none" onClick={() => filter("storage_offset", String(offset + 50))}>صفحهٔ بعد</button>}
    {action && <form onSubmit={transition} className="space-y-3">
      <h3 className="font-bold">{action.kind === "publish" ? "انتشار" : "بازنشستگی"} {action.plan.name}</h3>
      <label className="block"><span className="label">دلیل تغییر</span><input required className="input rounded-none" value={reason} maxLength={240} onChange={e => setReason(e.target.value)} /></label>
      <button type="submit" className="btn rounded-none" disabled={saving || reason.trim().length < 3}>تأیید تغییر وضعیت</button>
      <button type="button" className="btn-ghost rounded-none" onClick={() => setAction(null)}>انصراف</button>
    </form>}
    {dialog}
  </section>;
}
