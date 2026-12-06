import { useToast } from "../components/Toast";
import { FormDialog } from "../components/FormDialog";
import { useEffect, useState } from "react";
import { fmt, request } from "../api";
import { ErrorBox, Empty, Loading } from "../components/Widgets";

type Product = "sedasanj" | "jalase_negar";
interface TokenPackage { id: string; name: string; tokens: number; price_toman: number; active: boolean; product: Product }
const EMPTY = { name: "", tokens: 5_000_000, price_toman: 500_000, active: true, product: "sedasanj" as Product };
const PRODUCT_LABELS: Record<Product, string> = { sedasanj: "صداسنج", jalase_negar: "جلسه‌نگار" };

export default function TokenPackages() {
  const [items, setItems] = useState<TokenPackage[] | null>(null);
  const [form, setForm] = useState(EMPTY);
  const [createOpen, setCreateOpen] = useState(false);
  const notify = useToast();
  const [loadError, setLoadError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState<{ id: string; tokens: number; price_toman: number } | null>(null);

  async function reload() {
    setLoadError(null);
    try { setItems(await request<TokenPackage[]>("/v1/admin/token-packages")); }
    catch (reason) { setLoadError((reason as Error).message); }
  }
  useEffect(() => { void reload(); }, []);

  async function create(event: React.FormEvent) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    try {
      await request("/v1/admin/token-packages", { method: "POST", retry: false, body: { ...form, name: form.name.trim() } });
      notify("بستهٔ توکن ایجاد شد.");
      setForm(EMPTY); setCreateOpen(false); await reload();
    } catch (reason) { notify((reason as Error).message, "error"); } finally { setBusy(false); }
  }

  async function save(pack: TokenPackage, changes: Partial<TokenPackage>) {
    if (busy) return;
    setBusy(true);
    try {
      const next = { ...pack, ...changes };
      await request(`/v1/admin/token-packages/${pack.id}`, { method: "PATCH", body: { name: next.name, tokens: next.tokens, price_toman: next.price_toman, active: next.active, product: next.product } });
      notify("بستهٔ توکن به‌روزرسانی شد.");
      setEditing(null);
      await reload();
    } catch (reason) { notify((reason as Error).message, "error"); } finally { setBusy(false); }
  }

  return <div className="space-y-4">
    <button type="button" className="btn rounded-none" onClick={() => setCreateOpen(true)}>بسته توکن جدید</button>
    <FormDialog open={createOpen} title="بسته توکن جدید" onClose={() => { if (busy) return; setCreateOpen(false); }}>
      <form className="card grid gap-3 md:grid-cols-4" onSubmit={create}>
      <label className="md:col-span-2"><span className="label">نام بسته</span><input className="input" required minLength={2} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })}/></label>
      <label><span className="label">تعداد توکن</span><input className="input" type="number" required min={1000} value={form.tokens} onChange={(e) => setForm({ ...form, tokens: Number(fmt.latinDigits(e.target.value)) })}/></label>
      <label><span className="label">قیمت (تومان، بدون مالیات)</span><input className="input" type="number" required min={1000} value={form.price_toman} onChange={(e) => setForm({ ...form, price_toman: Number(fmt.latinDigits(e.target.value)) })}/></label>
      <label><span className="label">محصول</span><select className="input" value={form.product} onChange={(e) => setForm({ ...form, product: e.target.value as Product })}><option value="sedasanj">صداسنج</option><option value="jalase_negar">جلسه‌نگار</option></select></label>
      <div className="md:col-span-4"><button className="btn" disabled={busy}>افزودن بسته توکن</button></div>
    </form>
    </FormDialog>
    <div className="card overflow-x-auto">
      {loadError ? <ErrorBox message={loadError} /> : !items ? <Loading/> : items.length === 0 ? <Empty/> :
        <table className="table"><thead><tr><th>نام</th><th>محصول</th><th>توکن</th><th>قیمت</th><th>وضعیت</th><th/></tr></thead>
          <tbody>{items.map((pack) => <tr key={pack.id}>
            <td>{pack.name}</td><td>{PRODUCT_LABELS[pack.product]}</td>
            {editing?.id === pack.id ? <>
              <td><input className="input w-32" type="number" min={1000} value={editing.tokens} onChange={(e) => setEditing({ ...editing, tokens: Number(fmt.latinDigits(e.target.value)) })}/></td>
              <td><input className="input w-32" type="number" min={1000} value={editing.price_toman} onChange={(e) => setEditing({ ...editing, price_toman: Number(fmt.latinDigits(e.target.value)) })}/></td>
            </> : <><td>{fmt.int(pack.tokens)}</td><td>{fmt.toman(pack.price_toman)}</td></>}
            <td>{pack.active ? "فعال" : "غیرفعال"}</td>
            <td className="space-x-2 space-x-reverse">
              {editing?.id === pack.id
                ? <><button className="btn-ghost text-xs" disabled={busy} onClick={() => void save(pack, { tokens: editing.tokens, price_toman: editing.price_toman })}>ذخیره</button><button className="btn-ghost text-xs" onClick={() => setEditing(null)}>انصراف</button></>
                : <button className="btn-ghost text-xs" onClick={() => setEditing({ id: pack.id, tokens: pack.tokens, price_toman: pack.price_toman })}>ویرایش</button>}
              <button className="btn-ghost text-xs" disabled={busy} onClick={() => void save(pack, { active: !pack.active })}>{pack.active ? "غیرفعال‌سازی" : "فعال‌سازی"}</button>
            </td>
          </tr>)}</tbody></table>}
    </div>
  </div>;
}
