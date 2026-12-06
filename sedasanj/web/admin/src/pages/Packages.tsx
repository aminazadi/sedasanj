import { useToast } from "../components/Toast";
import { FormDialog } from "../components/FormDialog";
import { useTablePageSize } from "../lib/useTablePagination";
import { useEffect, useState } from "react";
import { fmt, request } from "../api";
import { useReasonDialog } from "../components/ReasonDialog";
import { ErrorBox, Empty, Loading, Pagination } from "../components/Widgets";
import { toOffset, useUrlParams } from "../lib/useUrlParams";
import type { Package, Page } from "../types";

const EMPTY = { name: "", minutes: 500, price_toman: 5000000, active: true };

export default function Packages() {
  const [limit] = useTablePageSize();
  const [filters, setFilters] = useUrlParams({ offset: "0" });
  const offset = toOffset(filters.offset);
  const setOffset = (value: number) => setFilters({ offset: String(value) });
  const [ask, dialog] = useReasonDialog();
  const [editing, setEditing] = useState<{ id: string; name: string; minutes: number; price_toman: number } | null>(null);
  const [page, setPage] = useState<Page<Package> | null>(null);
  const [form, setForm] = useState(EMPTY);
  const [createOpen, setCreateOpen] = useState(false);
  const notify = useToast();
  const [loadError, setLoadError] = useState<string | null>(null);

  async function reload() {
    try {
      setLoadError(null);
      setPage(await request<Page<Package>>(`/v1/admin/packages?offset=${offset}&limit=${limit}`));
    } catch (err) {
      setLoadError((err as Error).message);
    }
  }

  useEffect(() => {
    void reload();
  }, [limit, offset]);
  const packages = page?.items ?? null;

  async function create(event: React.FormEvent) {
    event.preventDefault();
    try {
      await request<Package>("/v1/admin/packages", { method: "POST", body: form });
      notify("بستهٔ اعتبار ایجاد شد.");
      setForm(EMPTY); setCreateOpen(false);
      await reload();
    } catch (err) {
      notify((err as Error).message, "error");
    }
  }

  async function save(pkg: Package) {
    if (!editing) return;
    const result = await ask(`ویرایش بستهٔ «${pkg.name}»؛ این تغییر روی خریدهای بعدی اثر می‌گذارد.`);
    if (!result) return;
    try {
      await request(`/v1/admin/packages/${pkg.id}`, { method: "PATCH", body: { name: editing.name.trim(), minutes: editing.minutes, price_toman: editing.price_toman, reason: result.reason } });
      notify("بستهٔ اعتبار به‌روزرسانی شد.");
      setEditing(null);
      await reload();
    } catch (err) {
      notify((err as Error).message, "error");
    }
  }

  async function toggle(pkg: Package) {
    const result = await ask(pkg.active ? `بستهٔ «${pkg.name}» غیرفعال می‌شود.` : `بستهٔ «${pkg.name}» دوباره فعال می‌شود.`);
    if (!result) return;
    try {
      if (pkg.active) await request(`/v1/admin/packages/${pkg.id}`, { method: "DELETE" });
      else await request(`/v1/admin/packages/${pkg.id}`, { method: "PATCH", body: { active: true, reason: result.reason } });
      notify(pkg.active ? "بستهٔ اعتبار غیرفعال شد." : "بستهٔ اعتبار فعال شد.");
      await reload();
    } catch (err) {
      notify((err as Error).message, "error");
    }
  }

  return (
    <div className="space-y-4">
      {dialog}
      <button type="button" className="btn rounded-none" onClick={() => setCreateOpen(true)}>بسته اعتبار جدید</button>
      <FormDialog open={createOpen} title="بسته اعتبار جدید" onClose={() => { setCreateOpen(false); }}>
<form className="card grid gap-3 md:grid-cols-4" onSubmit={create}>
        <div className="md:col-span-2">
          <label className="label">نام بسته</label>
          <input
            className="input"
            value={form.name}
            onChange={(event) => setForm({ ...form, name: event.target.value })}
            required
          />
        </div>
        <div>
          <label className="label">دقیقه</label>
          <input
            className="input"
            type="text"
            inputMode="numeric"
            value={fmt.digits(form.minutes)}
            onChange={(event) =>
              setForm({ ...form, minutes: Number(fmt.latinDigits(event.target.value)) })
            }
          />
        </div>
        <div>
          <label className="label">قیمت (تومان)</label>
          <input
            className="input"
            type="text"
            inputMode="numeric"
            value={fmt.digits(form.price_toman)}
            onChange={(event) =>
              setForm({ ...form, price_toman: Number(fmt.latinDigits(event.target.value)) })
            }
          />
        </div>
        <div className="md:col-span-4">
          <button className="btn">افزودن بسته</button>
        </div>
      </form>
      </FormDialog>

      <div className="card">
        {loadError ? <ErrorBox message={loadError} /> : !packages ? (
          <Loading />
        ) : packages.length === 0 ? (
          <Empty />
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>نام</th>
                <th>دقیقه</th>
                <th>قیمت</th>
                <th>وضعیت</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {packages.map((pkg) => (
                <tr key={pkg.id}>
                  {editing?.id === pkg.id ? (
                    <>
                      <td><input className="input" value={editing.name} onChange={(event) => setEditing({ ...editing, name: event.target.value })} /></td>
                      <td><input className="input" inputMode="numeric" value={fmt.digits(editing.minutes)} onChange={(event) => setEditing({ ...editing, minutes: Number(fmt.latinDigits(event.target.value)) || 0 })} /></td>
                      <td><input className="input" inputMode="numeric" value={fmt.digits(editing.price_toman)} onChange={(event) => setEditing({ ...editing, price_toman: Number(fmt.latinDigits(event.target.value)) || 0 })} /></td>
                      <td>{pkg.active ? "فعال" : "غیرفعال"}</td>
                      <td>
                        <button className="btn-ghost text-xs" disabled={!editing.name.trim() || editing.minutes < 1 || editing.price_toman < 1} onClick={() => void save(pkg)}>ذخیره</button>
                        <button className="btn-ghost text-xs" onClick={() => setEditing(null)}>انصراف</button>
                      </td>
                    </>
                  ) : (
                    <>
                      <td>{pkg.name}</td>
                      <td>{fmt.int(pkg.minutes)}</td>
                      <td>{fmt.toman(pkg.price_toman)}</td>
                      <td>{pkg.active ? "فعال" : "غیرفعال"}</td>
                      <td>
                        <button className="btn-ghost text-xs" onClick={() => setEditing({ id: pkg.id, name: pkg.name, minutes: pkg.minutes, price_toman: pkg.price_toman })}>ویرایش</button>
                        <button className="btn-ghost text-xs" onClick={() => void toggle(pkg)}>{pkg.active ? "غیرفعال" : "فعال‌سازی"}</button>
                      </td>
                    </>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      {page ? <Pagination offset={offset} limit={limit} total={page.total} onChange={setOffset} /> : null}
    </div>
  );
}
