import { useToast } from "../components/Toast";
import { FormDialog } from "../components/FormDialog";
import { DataTable } from "../components/DataTable";
import { useCallback, useEffect, useState } from "react";
import { request } from "../api";
import { Empty, ErrorBox, Loading } from "../components/Widgets";
import type { HelpCategory } from "../types";

interface Draft {
  id: string | null;
  slug: string;
  title: string;
  description: string;
  position: string;
}

const BLANK: Draft = { id: null, slug: "", title: "", description: "", position: "0" };

export default function HelpCategories() {
  const [items, setItems] = useState<HelpCategory[] | null>(null);
  const [draft, setDraft] = useState<Draft>(BLANK);
  const [busy, setBusy] = useState(false);
  const [categoryOpen, setCategoryOpen] = useState(false);
  const notify = useToast();
  const [loadError, setLoadError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setLoadError(null);
    try {
      setItems(await request<HelpCategory[]>("/v1/admin/help/categories"));
    } catch (err) {
      setLoadError((err as Error).message);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  async function save() {
    setBusy(true);
    try {
      const body = {
        slug: draft.slug.trim().toLowerCase(),
        title: draft.title.trim(),
        description: draft.description.trim(),
        position: Number(draft.position) || 0,
      };
      if (draft.id) {
        await request(`/v1/admin/help/categories/${draft.id}`, { method: "PUT", body });
      } else {
        await request("/v1/admin/help/categories", { method: "POST", body });
      }
      notify(draft.id ? "دستهٔ راهنما به‌روزرسانی شد." : "دستهٔ راهنما ایجاد شد.");
      setDraft(BLANK);
      setCategoryOpen(false);
      await reload();
    } catch (err) {
      notify((err as Error).message, "error");
    } finally {
      setBusy(false);
    }
  }

  async function remove(category: HelpCategory) {
    if (!window.confirm(`دستهٔ «${category.title}» حذف شود؟ مقاله‌های آن بدون دسته می‌مانند.`)) return;
    try {
      await request(`/v1/admin/help/categories/${category.id}`, { method: "DELETE" });
      notify("دستهٔ راهنما حذف شد.");
      await reload();
    } catch (err) {
      notify((err as Error).message, "error");
    }
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-extrabold text-slate-900">دسته‌های راهنما</h1>
        <p className="text-sm text-slate-500">مثلاً «نصب»، «خطاهای آپلود»، «به‌روزرسانی».</p>
      </div>
      <button type="button" className="btn rounded-none" onClick={() => {  setDraft(BLANK); setCategoryOpen(true); }}>دسته جدید</button>
      <FormDialog open={categoryOpen} title={draft.id ? "ویرایش دسته" : "دسته جدید"}
 onClose={() => { if (!busy) setCategoryOpen(false); }}>
      <div className="card grid gap-3 sm:grid-cols-4">
        <div>
          <label className="label">عنوان</label>
          <input className="input" value={draft.title} onChange={(e) => setDraft({ ...draft, title: e.target.value })} />
        </div>
        <div>
          <label className="label">نشانی (slug)</label>
          <input className="input" dir="ltr" value={draft.slug} onChange={(e) => setDraft({ ...draft, slug: e.target.value.toLowerCase() })} />
        </div>
        <div>
          <label className="label">ترتیب</label>
          <input className="input" dir="ltr" inputMode="numeric" value={draft.position} onChange={(e) => setDraft({ ...draft, position: e.target.value })} />
        </div>
        <div className="flex items-end gap-2">
          <button type="button" className="btn" disabled={busy} onClick={() => void save()}>
            {draft.id ? "ذخیرهٔ تغییر" : "افزودن دسته"}
          </button>

        </div>
        <div className="sm:col-span-4">
          <label className="label">توضیح کوتاه</label>
          <input className="input" value={draft.description} onChange={(e) => setDraft({ ...draft, description: e.target.value })} />
        </div>
      </div>
      </FormDialog>
      {loadError ? <ErrorBox message={loadError} /> : items === null ? (
        <Loading />
      ) : items.length === 0 ? (
        <Empty>هنوز دسته‌ای نیست.</Empty>
      ) : (
        <div className="card overflow-x-auto p-0">
          <DataTable tableId="helpcategories_0" className="table">
            <thead>
              <tr>
                <th>عنوان</th>
                <th>نشانی</th>
                <th>مقاله‌ها</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.id}>
                  <td className="font-bold">{c.title}</td>
                  <td dir="ltr" className="text-xs text-slate-500">
                    {c.slug}
                  </td>
                  <td>{c.article_count}</td>
                  <td className="flex gap-2">
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      onClick={() =>
                        {  setDraft({ id: c.id, slug: c.slug, title: c.title, description: c.description, position: String(c.position) }); setCategoryOpen(true); }
                      }
                    >
                      ویرایش
                    </button>
                    <button type="button" className="btn btn-ghost btn-sm text-rose-600" onClick={() => void remove(c)}>
                      حذف
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </DataTable>
        </div>
      )}
    </div>
  );
}
