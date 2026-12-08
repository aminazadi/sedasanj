import { PasswordInput } from "@cbi/web-shared/components/PasswordInput";
import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { request } from "../api";
import { useToast } from "../components/Toast";
import { ErrorBox, Loading } from "../components/Widgets";
import { formatBytes } from "../sanitize";

type Protocol = "ftps" | "sftp" | "ftp";
type Tab = "status" | "destination" | "history";
type Destination = {
  protocol: Protocol; host: string; port: number; directory: string;
  username: string; host_fingerprint: string;
};
type Schedule = {
  enabled: boolean; hour: number; minute: number; pause_minutes: number;
  local_retention_days: number; local_keep_last: number;
  remote_retention_days: number; remote_keep_last: number;
};
type Settings = Schedule & {
  destination: Destination | null; destination_verified: boolean;
  has_credentials: boolean; plain_ftp_allowed: boolean;
};
type Run = {
  id: string; kind: "backup" | "probe" | "drill"; status: string;
  details: {
    sha256?: string; size_bytes?: number; local_pruned?: boolean; retired_at?: string;
    captured_at?: string; remote_index?: string; duration_seconds?: number;
  };
  error_code: string | null; action: string | null;
  created_at: string; completed_at: string | null;
};
type Status = {
  destination_verified: boolean; enabled: boolean; last_host_contact: string | null;
  last_local_backup: Run | null; last_remote_backup: Run | null; latest: Record<Run["kind"], Run | null>;
};
type History = { items: Run[]; next_offset: number | null };
type Action = { kind: "save" | "test" | "capture" } | { kind: "retry" | "drill"; run: Run };

const BASE = "/v1/admin/platform-backups";
const TABS: Record<Tab, string> = {
  status: "وضعیت", destination: "مقصد و زمان‌بندی", history: "تاریخچه و آزمون بازیابی",
};
const KINDS: Record<Run["kind"], string> = {
  backup: "بک‌آپ مرکزی", probe: "آزمون مقصد", drill: "آزمون بازیابی",
};
const STATES: Record<string, string> = {
  queued: "در صف", capturing: "در حال ثبت", local_verified: "ثبت محلی",
  transferring: "در حال انتقال", succeeded: "موفق", failed: "ناموفق",
};
const DEFAULT_DESTINATION: Destination = {
  protocol: "ftps", host: "", port: 21, directory: "/", username: "", host_fingerprint: "",
};
const EMPTY_SECRET = { password: "", private_key: "", passphrase: "" };

function localDate(value?: string | null) {
  return value ? new Date(value).toLocaleString("fa-IR", { timeZone: "Asia/Tehran" }) : "—";
}

export default function PlatformBackups() {
  const [params, setParams] = useSearchParams();
  const rawTab = params.get("tab");
  const tab: Tab = rawTab === "destination" || rawTab === "history" ? rawTab : "status";
  const kindFilter = params.get("kind") ?? "";
  const statusFilter = params.get("status") ?? "";
  const offsetText = params.get("offset") ?? "";
  const offset = /^\d{1,8}$/.test(offsetText) ? Number(offsetText) : 0;
  const [settings, setSettings] = useState<Settings | null>(null);
  const [status, setStatus] = useState<Status | null>(null);
  const [history, setHistory] = useState<History | null>(null);
  const [destination, setDestination] = useState<Destination>(DEFAULT_DESTINATION);
  const [credentials, setCredentials] = useState(EMPTY_SECRET);
  const [action, setAction] = useState<Action | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [refresh, setRefresh] = useState(0);
  const notify = useToast();

  useEffect(() => {
    let cancelled = false;
    request<Settings>(BASE + "/settings").then((value) => {
      if (!cancelled) {
        setSettings(value);
        setDestination(value.destination ?? DEFAULT_DESTINATION);
      }
    }).catch((reason: Error) => { if (!cancelled) setError(reason.message); });
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    let cancelled = false;
    const query = new URLSearchParams({ offset: String(offset) });
    if (kindFilter in KINDS) query.set("kind", kindFilter);
    if (statusFilter in STATES) query.set("status", statusFilter);
    async function load() {
      try {
        const next = await request<Status>(BASE + "/status");
        const page = tab === "history" ? await request<History>(BASE + "/runs?" + query) : null;
        if (!cancelled) {
          setStatus(next);
          if (page) setHistory(page);
        }
      } catch (reason) {
        if (!cancelled) setError((reason as Error).message);
      }
    }
    void load();
    const timer = window.setInterval(() => void load(), 8000);
    return () => { cancelled = true; window.clearInterval(timer); };
  }, [tab, kindFilter, statusFilter, offset, refresh]);

  function updateParam(key: string, value: string) {
    setParams((previous) => {
      const next = new URLSearchParams(previous);
      if (value) next.set(key, value);
      else next.delete(key);
      if (key === "kind" || key === "status") next.delete("offset");
      return next;
    });
  }

  async function perform(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!action || !settings) return;
    const data = new FormData(event.currentTarget);
    const body = {
      current_password: String(data.get("password") ?? ""),
      totp_code: String(data.get("totp") || "") || null,
    };
    setPending(true);
    setError(null);
    try {
      if (action.kind === "save") {
        const { destination: _saved, has_credentials: _savedCredentials,
          destination_verified: _verified, plain_ftp_allowed: _allowed, ...schedule } = settings;
        const next = await request<Settings>(BASE + "/settings", {
          method: "PUT", body: { ...body, schedule, destination,
            credentials: Object.values(credentials).some(Boolean) ? credentials : null },
        });
        setSettings(next);
        setDestination(next.destination ?? DEFAULT_DESTINATION);
        setCredentials(EMPTY_SECRET);
      } else if (action.kind === "test") {
        await request(BASE + "/test", { method: "POST", body });
      } else if (action.kind === "capture") {
        await request(BASE + "/runs", { method: "POST", body: { ...body, confirm_maintenance: true } });
      } else if (action.kind === "retry") {
        await request(BASE + "/runs/" + action.run.id + "/retry", { method: "POST", body });
      } else if (action.kind === "drill") {
        await request(BASE + "/runs/" + action.run.id + "/drills", { method: "POST", body: {
          ...body, succeeded: data.get("result") === "passed", archive_sha256: data.get("sha256"),
          duration_seconds: Number(data.get("seconds")),
        } });
      }
      setAction(null);
      setRefresh((value) => value + 1);
      notify("درخواست ثبت شد.");
    } catch (reason) {
      setError((reason as Error).message);
    } finally {
      setPending(false);
    }
  }

  if (!settings || !status) return error ? <ErrorBox message={error} /> : <Loading />;
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-bold">پشتیبان‌گیری و بازیابی</h1>
        <Link className="btn-ghost rounded-none" to="/tenant-databases">دیتابیس سازمان‌ها</Link>
      </div>
      <nav className="flex flex-wrap gap-2 border-b pb-2" aria-label="بخش‌های پشتیبان‌گیری">
        {(Object.entries(TABS) as [Tab, string][]).map(([id, label]) => (
          <button type="button" key={id} aria-current={tab === id ? "page" : undefined}
            className={(tab === id ? "btn-primary" : "btn-ghost") + " rounded-none"}
            onClick={() => updateParam("tab", id)}>{label}</button>
        ))}
      </nav>
      <ErrorBox message={error} />

      {tab === "status" && (
        <section className="space-y-4">
          <dl className="grid gap-px border bg-slate-400/40 sm:grid-cols-2 lg:grid-cols-3">
            {[
              ["زمان‌بندی", status.enabled ? "فعال" : "خاموش"],
              ["آخرین ارتباط اجراکننده", localDate(status.last_host_contact)],
              ["آخرین ثبت محلی", localDate(status.last_local_backup?.details.captured_at)],
              ["آخرین تأیید روی مقصد", localDate(status.last_remote_backup?.completed_at)],
              ["آخرین آزمون مقصد", status.latest.probe ? STATES[status.latest.probe.status] : "—"],
              ["آخرین آزمون بازیابی", status.latest.drill ? STATES[status.latest.drill.status] : "—"],
            ].map(([label, value]) => (
              <div key={label} className="bg-white p-3 dark:bg-slate-900">
                <dt className="text-sm">{label}</dt><dd className="mt-1 font-semibold">{value}</dd>
              </div>
            ))}
          </dl>
          <button className="btn-primary rounded-none" type="button" disabled={!status.destination_verified}
            onClick={() => setAction({ kind: "capture" })}>پشتیبان‌گیری فوری</button>
        </section>
      )}

      {tab === "destination" && (
        <section className="space-y-4 border p-4">
          <h2 className="font-bold">مقصد و زمان‌بندی</h2>
          <form className="space-y-4" onSubmit={(event) => {
            event.preventDefault();
            setAction({ kind: "save" });
          }}>
            <div className="grid gap-3 sm:grid-cols-2">
              <label className="label">پروتکل
                <select className="input rounded-none" value={destination.protocol} onChange={(event) => {
                  const protocol = event.target.value as Protocol;
                  setDestination({ ...destination, protocol, port: protocol === "sftp" ? 22 : 21 });
                  setCredentials(EMPTY_SECRET);
                }}>
                  <option value="ftps">FTPS</option><option value="sftp">SFTP</option>
                  <option value="ftp" disabled={!settings.plain_ftp_allowed}>FTP</option>
                </select>
              </label>
              <label className="label">پورت
                <input className="input rounded-none" type="number" dir="ltr" min={1} max={65535}
                  required value={destination.port} onChange={(event) =>
                    setDestination({ ...destination, port: Number(event.target.value) })} />
              </label>
              {([["host", "میزبان"], ["directory", "پوشهٔ مقصد"], ["username", "نام کاربری"]] as const)
                .map(([key, label]) => (
                  <label key={key} className="label">{label}
                    <input className="input rounded-none" dir="ltr" required value={destination[key]}
                      onChange={(event) => setDestination({ ...destination, [key]: event.target.value })} />
                  </label>
                ))}
              <div className="label"><label htmlFor="backup-destination-password">رمز مقصد</label>
                <PasswordInput id="backup-destination-password" className="input rounded-none" dir="ltr" autoComplete="new-password"
                  value={credentials.password} onChange={(event) =>
                    setCredentials({ ...credentials, password: event.target.value })} />
              </div>
              {destination.protocol === "sftp" && <>
                <label className="label">اثر انگشت SHA-256 کلید میزبان
                  <input className="input rounded-none" dir="ltr" required value={destination.host_fingerprint}
                    onChange={(event) => setDestination({ ...destination, host_fingerprint: event.target.value })} />
                </label>
                <div className="label"><label htmlFor="backup-private-key-passphrase">عبارت عبور کلید خصوصی</label>
                  <PasswordInput id="backup-private-key-passphrase" className="input rounded-none" dir="ltr" autoComplete="new-password"
                    value={credentials.passphrase} onChange={(event) =>
                      setCredentials({ ...credentials, passphrase: event.target.value })} />
                </div>
                <label className="label sm:col-span-2">کلید خصوصی SFTP
                  <textarea className="input rounded-none" dir="ltr" rows={3} value={credentials.private_key}
                    onChange={(event) => setCredentials({ ...credentials, private_key: event.target.value })} />
                </label>
              </>}
              <label className="label">زمان اجرای روزانه به وقت تهران
                <input className="input rounded-none" dir="ltr" type="time" required
                  value={String(settings.hour).padStart(2, "0") + ":" + String(settings.minute).padStart(2, "0")}
                  onChange={(event) => {
                    const [hour, minute] = event.target.value.split(":").map(Number);
                    if (Number.isInteger(hour) && Number.isInteger(minute)) setSettings({ ...settings, hour, minute });
                  }} />
              </label>
              {([
                ["pause_minutes", "سقف توقف به دقیقه", 5, 120],
                ["local_retention_days", "روزهای نگهداشت محلی", 1, 365],
                ["local_keep_last", "حداقل نسخهٔ محلی", 2, 100],
                ["remote_retention_days", "روزهای نگهداشت مقصد", 1, 3650],
                ["remote_keep_last", "حداقل نسخه در مقصد", 2, 1000],
              ] as const).map(([key, label, min, max]) => (
                <label className="label" key={key}>{label}
                  <input className="input rounded-none" type="number" dir="ltr" required min={min} max={max}
                    value={settings[key]} onChange={(event) =>
                      setSettings({ ...settings, [key]: Number(event.target.value) })} />
                </label>
              ))}
            </div>
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={settings.enabled} disabled={!status.destination_verified}
                onChange={(event) => setSettings({ ...settings, enabled: event.target.checked })} />
              بک‌آپ زمان‌بندی‌شده فعال باشد
            </label>
            <div className="flex flex-wrap gap-2">
              <button className="btn-primary rounded-none" type="submit">ذخیرهٔ تنظیمات</button>
              <button className="btn-ghost rounded-none" type="button" disabled={!settings.destination}
                onClick={() => setAction({ kind: "test" })}>آزمون مقصد ذخیره‌شده</button>
            </div>
          </form>
        </section>
      )}

      {tab === "history" && (
        <section className="space-y-3">
          <div className="flex flex-wrap gap-3">
            <label className="label">نوع اجرا
              <select className="input rounded-none" value={kindFilter} onChange={(event) => updateParam("kind", event.target.value)}>
                <option value="">همه</option>
                {Object.entries(KINDS).map(([value, name]) => <option key={value} value={value}>{name}</option>)}
              </select>
            </label>
            <label className="label">وضعیت
              <select className="input rounded-none" value={statusFilter} onChange={(event) => updateParam("status", event.target.value)}>
                <option value="">همه</option>
                {Object.entries(STATES).map(([value, name]) => <option key={value} value={value}>{name}</option>)}
              </select>
            </label>
          </div>
          {!history ? <Loading /> : <div className="overflow-x-auto border">
            <table className="table">
              <thead><tr><th>اجرا</th><th>زمان</th><th>وضعیت</th><th>حجم</th><th>اقدام</th></tr></thead>
              <tbody>
                {history.items.map((row) => <tr key={row.id}>
                  <td>{KINDS[row.kind]}
                    {row.details.remote_index && <details className="mt-1 text-xs">
                      <summary>نام و هش فایل</summary>
                      <code dir="ltr" className="block break-all">{row.details.remote_index}</code>
                      <code dir="ltr" className="block break-all">{row.details.sha256}</code>
                    </details>}
                  </td><td>{localDate(row.completed_at ?? row.created_at)}
                    {row.details.duration_seconds && <div>{row.details.duration_seconds.toLocaleString("fa-IR")} ثانیه</div>}
                  </td>
                  <td>{STATES[row.status] || row.status}
                    {row.error_code && <div className="mt-1 text-sm">
                      <code dir="ltr">{row.error_code}</code><p>{row.action}</p>
                    </div>}
                  </td>
                  <td>{row.details.size_bytes ? formatBytes(row.details.size_bytes) : "—"}</td>
                  <td>
                    {row.kind === "backup" && row.status === "failed" && row.details.sha256 && !row.details.local_pruned &&
                      <button className="btn-ghost rounded-none" type="button"
                        onClick={() => setAction({ kind: "retry", run: row })}>ارسال مجدد</button>}
                    {row.kind === "backup" && row.status === "succeeded" &&
                      <button className="btn-ghost rounded-none" type="button"
                        onClick={() => setAction({ kind: "drill", run: row })}>ثبت آزمون بازیابی</button>}
                  </td>
                </tr>)}
                {history.items.length === 0 && <tr><td colSpan={5}>اجرایی برای این فیلترها ثبت نشده است.</td></tr>}
              </tbody>
            </table>
          </div>}
          <div className="flex gap-2">
            {offset > 0 && <button className="btn-ghost rounded-none" type="button"
              onClick={() => updateParam("offset", String(Math.max(0, offset - 25)))}>قبلی</button>}
            {history?.next_offset != null && <button className="btn-ghost rounded-none" type="button"
              onClick={() => updateParam("offset", String(history.next_offset))}>بعدی</button>}
          </div>
        </section>
      )}

      {action && <div className="fixed inset-0 z-50 grid place-items-center bg-black/50 p-4">
        <form role="dialog" aria-modal="true" aria-labelledby="backup-confirmation"
          className="w-full max-w-md space-y-3 border bg-white p-5 dark:bg-slate-900" onSubmit={(event) => void perform(event)}>
          <h2 id="backup-confirmation" className="font-bold">تأیید هویت مدیر</h2>
          {action.kind === "capture" && <p>نوشتن در سرویس‌ها حین ثبت نسخه حداکثر {settings.pause_minutes.toLocaleString("fa-IR")} دقیقه متوقف می‌شود.</p>}
          <ErrorBox message={error} />
          <div className="label"><label htmlFor="backup-operator-password">رمز حساب مدیر</label>
            <PasswordInput id="backup-operator-password" autoFocus className="input rounded-none" name="password" autoComplete="current-password" required />
          </div>
          <label className="label">کد دومرحله‌ای حساب
            <input className="input rounded-none" name="totp" dir="ltr" pattern="[0-9]{6}" inputMode="numeric" autoComplete="one-time-code" />
          </label>
          {action.kind === "drill" && <>
            <label className="label">هش آرشیو از گزارش بازیابی
              <input className="input rounded-none" name="sha256" dir="ltr" pattern="[a-f0-9]{64}" required />
            </label>
            <label className="label">زمان بازیابی به ثانیه
              <input className="input rounded-none" name="seconds" type="number" min={1} required />
            </label>
            <label className="label">نتیجهٔ آزمون
              <select className="input rounded-none" name="result" defaultValue="" required>
                <option value="" disabled>انتخاب کنید</option><option value="passed">موفق</option><option value="failed">ناموفق</option>
              </select>
            </label>
          </>}
          <div className="flex gap-2">
            <button type="submit" className="btn-primary rounded-none" disabled={pending}>تأیید</button>
            <button type="button" className="btn-ghost rounded-none" disabled={pending}
              onClick={() => { setAction(null); setError(null); }}>انصراف</button>
          </div>
        </form>
      </div>}
    </div>
  );
}
