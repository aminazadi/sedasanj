import { useState, type FormEvent } from "react";
import { useResource } from "@cbi/web-shared/lib/useResource";
import { fmt, request } from "../api";
import { useAuth } from "../auth";
import { useSensitiveAction } from "./SensitiveActionDialog";
import { useToast } from "./Toast";
import { ErrorBox } from "./Widgets";
import { formatBytes } from "../sanitize";

const switches = [
  ["checkout", "عرضهٔ پلن به این حساب"], ["enforce", "اعمال سهمیهٔ آپلود"],
  ["retention", "ثبت زمان حذف برای صوت تازه"], ["delete_enabled", "اجرای حذف خودکار"],
] as const;
type Flags = Record<typeof switches[number][0], boolean>;
type Rollout = Flags & { revision: number; pilot_gate: boolean; deletion_gate: boolean; gift_effective_at: string | null };
type Preview = { files: number; bytes: number };

export default function StoragePilotSettings({ tenantId }: { tenantId: string }) {
  const { session } = useAuth();
  const [open, setOpen] = useState(false);
  if (session?.role !== "super_admin") return null;
  return <section className="space-y-2">
    <button type="button" className="btn-ghost rounded-none" aria-expanded={open} onClick={() => setOpen(!open)}>
      تنظیمات پایلوت ذخیره‌سازی
    </button>
    {open && <PilotForm tenantId={tenantId} />}
  </section>;
}

function PilotForm({ tenantId }: { tenantId: string }) {
  const endpoint = `/v1/admin/storage/accounts/${tenantId}`;
  const rollout = useResource((signal) => request<Rollout>(`${endpoint}/rollout`, { signal }), [tenantId]);
  const [draft, setDraft] = useState<Partial<Flags>>({});
  const [preview, setPreview] = useState<Preview | null>(null);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [ask, dialog] = useSensitiveAction();
  const notify = useToast();
  const saved = rollout.data;
  const value = saved && { ...saved, ...draft };

  async function inspect() {
    setError(null); setBusy(true);
    try { setPreview(await request<Preview>(`${endpoint}/retention-preview`)); }
    catch (failure) { setError((failure as Error).message); }
    finally { setBusy(false); }
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!value || busy) return;
    const proof = await ask("تأیید تغییر تنظیمات پایلوت این حساب");
    if (!proof) return;
    setBusy(true); setError(null);
    try {
      await request(`${endpoint}/rollout`, { method: "PUT", retry: false, body: {
        ...proof, revision: value.revision, reason: reason.trim(), preview_files: preview?.files ?? null,
        checkout: value.checkout, enforce: value.enforce, retention: value.retention, delete_enabled: value.delete_enabled,
      } });
      setDraft({}); setReason(""); setPreview(null); rollout.reload(); notify("تنظیمات پایلوت ثبت شد.");
    } catch (failure) { setError((failure as Error).message); }
    finally { setBusy(false); }
  }

  return <div className="space-y-3 border p-3">
    <ErrorBox message={error || rollout.error} />
    {rollout.status === "error" && <button className="btn-ghost rounded-none" type="button" onClick={() => rollout.reload()}>دریافت دوبارهٔ تنظیمات</button>}
    {value && <form onSubmit={save} className="space-y-3">
      {!value.pilot_gate && <p>پایلوت در تنظیمات استقرار خاموش است.</p>}
      <fieldset disabled={busy || rollout.loading} className="space-y-2">
        {switches.map(([key, label]) => <label className="flex items-center gap-2" key={key}>
          <input type="checkbox" checked={value[key]} disabled={key === "delete_enabled" && !value.retention}
            onChange={(e) => setDraft({ ...draft, [key]: e.target.checked, ...(key === "retention" && !e.target.checked ? { delete_enabled: false } : {}) })} />{label}
        </label>)}
        {!value.deletion_gate && <p>حذف فیزیکی در تنظیمات استقرار خاموش است.</p>}
        <button type="button" className="btn-ghost rounded-none" onClick={() => void inspect()}>پیش‌نمایش حذف</button>
        {preview && <p role="status">{fmt.int(preview.files)} فایل · {formatBytes(preview.bytes)}</p>}
        <label className="block"><span className="label">دلیل تغییر</span><input required className="input rounded-none" value={reason} maxLength={240} onChange={(e) => setReason(e.target.value)} /></label>
        <button type="submit" className="btn rounded-none" disabled={reason.trim().length < 3 || (value.delete_enabled && !saved?.delete_enabled && !preview)}>ذخیرهٔ پایلوت</button>
      </fieldset>
    </form>}
    {dialog}
  </div>;
}
