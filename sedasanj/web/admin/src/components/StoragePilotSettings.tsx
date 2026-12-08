import { useState, type FormEvent } from "react";
import { useResource } from "@cbi/web-shared/lib/useResource";
import { fmt, request } from "../api";
import { useAuth } from "../auth";
import { useSensitiveAction } from "./SensitiveActionDialog";
import { useToast } from "./Toast";
import { ErrorBox } from "./Widgets";
import { formatBytes } from "../sanitize";

const switches = [
  ["checkout", "عرضهٔ پلن به این حساب"], ["rotation", "روتیشن صوت قدیمی هنگام پرشدن فضا"],
  ["retention", "ثبت زمان حذف برای صوت تازه"], ["delete_enabled", "اجرای حذف خودکار"],
] as const;
type Flags = Record<typeof switches[number][0], boolean>;
type Rollout = Flags & { revision: number; pilot_gate: boolean; deletion_gate: boolean; gift_effective_at: string | null };
type Preview = { files: number; bytes: number; fingerprint: string; rotation_files?: number; rotation_bytes?: number; rotation_fingerprint?: string };
type Reconciliation = {
  measured_at: string; complete: boolean; stable: boolean; expected: number;
  missing: number; wrong_size: number; unexpected: number; invalid_location: number;
  conflicting_reference: number; recent_untracked: number;
};
type PendingDeletion = {
  audio_id: string; bytes: number; queued_at: string; next_attempt_at: string | null; attempts: number;
  queued_by_rotation: boolean | null;
  paused: boolean;
};

export default function StoragePilotSettings({ tenantId }: { tenantId: string }) {
  const { session } = useAuth();
  const [open, setOpen] = useState(false);
  if (session?.role !== "super_admin") return null;
  return <section className="space-y-2">
    <button type="button" className="btn-ghost rounded-none" aria-expanded={open} onClick={() => setOpen(!open)}>
      تنظیمات پایلوت ذخیره‌سازی
    </button>
    {open && <PilotForm key={tenantId} tenantId={tenantId} />}
  </section>;
}

function PilotForm({ tenantId }: { tenantId: string }) {
  const endpoint = `/v1/admin/storage/accounts/${tenantId}`;
  const rollout = useResource((signal) => request<Rollout>(`${endpoint}/rollout`, { signal }), [tenantId]);
  const [draft, setDraft] = useState<Partial<Flags>>({});
  const [preview, setPreview] = useState<Preview | null>(null);
  const [comparison, setComparison] = useState<Reconciliation | null>(null);
  const [queue, setQueue] = useState<PendingDeletion[] | null>(null);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [ask, dialog] = useSensitiveAction();
  const notify = useToast();
  const saved = rollout.data;
  const value = saved && { ...saved, ...draft };
  const needsTimedPreview = value?.delete_enabled && value.retention && !(saved?.delete_enabled && saved.retention);
  const needsRotationPreview = value?.delete_enabled && value.rotation && !(saved?.delete_enabled && saved.rotation);

  async function inspect() {
    setError(null); setBusy(true);
    try { setPreview(await request<Preview>(`${endpoint}/retention-preview?rotation=${Boolean(value?.rotation)}`)); }
    catch (failure) { setError((failure as Error).message); }
    finally { setBusy(false); }
  }

  async function reconcile() {
    setError(null); setComparison(null); setBusy(true);
    try { setComparison(await request<Reconciliation>(`${endpoint}/reconciliation`, { method: "POST", retry: false })); }
    catch (failure) { setError((failure as Error).message); }
    finally { setBusy(false); }
  }

  async function loadQueue() {
    setError(null); setBusy(true);
    try { setQueue(await request<PendingDeletion[]>(`${endpoint}/retention-queue`)); }
    catch (failure) { setError((failure as Error).message); }
    finally { setBusy(false); }
  }

  async function cancelDeletion(id: string) {
    const proof = await ask("تأیید بازگرداندن فایل از صف حذف");
    if (!proof) return;
    setError(null); setBusy(true);
    try {
      await request(`${endpoint}/retention-queue/${id}/cancel`, {
        method: "POST", retry: false, body: { ...proof, reason: reason.trim() },
      });
      setQueue((rows) => rows?.filter((row) => row.audio_id !== id) ?? null);
      setPreview(null); setReason(""); notify("فایل از صف حذف خارج شد.");
    } catch (failure) { setError((failure as Error).message); }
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
        preview_fingerprint: preview?.fingerprint ?? null,
        rotation_fingerprint: preview?.rotation_fingerprint ?? null,
        checkout: value.checkout, rotation: value.rotation, retention: value.retention, delete_enabled: value.delete_enabled,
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
          <input type="checkbox" checked={value[key] ?? false} disabled={key === "delete_enabled" && !value.retention && !value.rotation}
            onChange={(e) => {
              const next = { ...draft, [key]: e.target.checked };
              if (!(next.retention ?? saved?.retention) && !(next.rotation ?? saved?.rotation)) next.delete_enabled = false;
              setDraft(next);
              setPreview(null);
            }} />{label}
        </label>)}
        {!value.deletion_gate && <p>حذف فیزیکی در تنظیمات استقرار خاموش است.</p>}
        <button type="button" className="btn-ghost rounded-none" onClick={() => void inspect()}>پیش‌نمایش حذف</button>
        {preview && <div role="status">
          <p>حذف زمان‌دار {fmt.int(preview.files)} فایل · {formatBytes(preview.bytes)}</p>
          {preview.rotation_files != null && <p>نوبت اول روتیشن {fmt.int(preview.rotation_files)} فایل · {formatBytes(preview.rotation_bytes ?? 0)}</p>}
        </div>}
        <button type="button" className="btn-ghost rounded-none" onClick={() => void reconcile()}>تطبیق انبار و دیتابیس</button>
        {comparison && <div role="status" className="space-y-1">
          <p>{new Date(comparison.measured_at).toLocaleString("fa-IR")}</p>
          {!comparison.complete ? <p>اسکن به سقف بررسی رسید. نتیجه برای این حساب کامل نیست.</p>
            : !comparison.stable ? <p>فهرست فایل‌ها هنگام بررسی تغییر کرد. دوباره تطبیق بگیرید.</p>
            : <dl className="grid gap-1 sm:grid-cols-2">
                <div><dt>فایل ثبت‌شده</dt><dd>{fmt.int(comparison.expected)}</dd></div>
                <div><dt>فایل پیدا نشد</dt><dd>{fmt.int(comparison.missing)}</dd></div>
                <div><dt>اختلاف حجم</dt><dd>{fmt.int(comparison.wrong_size)}</dd></div>
                <div><dt>فایل قدیمیِ بدون سابقه</dt><dd>{fmt.int(comparison.unexpected)}</dd></div>
                <div><dt>مسیر نامعتبر</dt><dd>{fmt.int(comparison.invalid_location)}</dd></div>
                <div><dt>ارجاع متعارض</dt><dd>{fmt.int(comparison.conflicting_reference)}</dd></div>
                <div><dt>فایل تازه در انتظار بررسی</dt><dd>{fmt.int(comparison.recent_untracked)}</dd></div>
              </dl>}
        </div>}
        <label className="block"><span className="label">دلیل تغییر</span><input required className="input rounded-none" value={reason} maxLength={240} onChange={(e) => setReason(e.target.value)} /></label>
        <button type="button" className="btn-ghost rounded-none" onClick={() => void loadQueue()}>نمایش صف حذف</button>
        {queue && (queue.length ? <ul className="space-y-2">
          {queue.map((row) => <li key={row.audio_id} className="flex flex-wrap items-center gap-2 border p-2">
            <bdi>{row.audio_id}</bdi><span>{formatBytes(row.bytes)}</span>
            <span>{row.queued_by_rotation === true ? "روتیشن" : row.queued_by_rotation === false ? "نگهداشت زمان‌دار" : "صف قبلی"}</span>
            <span>تلاش‌ها {fmt.int(row.attempts)}</span>
            <time dateTime={row.queued_at}>{new Date(row.queued_at).toLocaleString("fa-IR")}</time>
            {row.paused ? <span>حذف متوقف است</span>
              : row.next_attempt_at && <span>نوبت بعد {new Date(row.next_attempt_at).toLocaleString("fa-IR")}</span>}
            <button type="button" className="btn-ghost rounded-none" disabled={reason.trim().length < 3}
              onClick={() => void cancelDeletion(row.audio_id)}>بازگرداندن فایل</button>
          </li>)}
        </ul> : <p role="status">فایلی در صف حذف خودکار نیست.</p>)}
        <button type="submit" className="btn rounded-none" disabled={reason.trim().length < 3 || (needsTimedPreview && !preview) || (needsRotationPreview && !preview?.rotation_fingerprint)}>ذخیرهٔ پایلوت</button>
      </fieldset>
    </form>}
    {dialog}
  </div>;
}
