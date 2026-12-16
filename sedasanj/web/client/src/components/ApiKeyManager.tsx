import { PasswordInput } from "@cbi/web-shared/components/PasswordInput";
import { ErrorToast, useToast } from "@cbi/web-shared/components/Toast";
import { Icon } from "@iconify/react";
import keyIcon from "@iconify-icons/lucide/key-round";
import triangleAlertIcon from "@iconify-icons/lucide/triangle-alert";
import xIcon from "@iconify-icons/lucide/x";
import { useEffect, useMemo, useState } from "react";
import ToggleSwitch from "@cbi/web-shared/components/ToggleSwitch";
import JalaliDatePicker from "@cbi/web-shared/components/JalaliDatePicker";
import { request } from "../api";
import { freePbxModuleConfig, issabelModuleConfig, pythonAgentConfig } from "../agentConfig";
import ConfirmDialog from "./ConfirmDialog";
import { EMPTY_STATE_ART } from "./pageArt";
import type { ApiKey, ApiKeyCreated } from "../types";

type ArchiveFormat = "gzip" | "zip";

const SCOPE_OPTIONS: { value: string; label: string }[] = [
  { value: "ingest:write", label: "ارسال تماس و داخلی‌ها" },
  { value: "module:sync", label: "به‌روزرسانی و گزارش ماژول مرکز تلفن" },
  { value: "crm:write", label: "ثبت نتیجه CRM" },
  { value: "calls:read", label: "خواندن تماس‌ها و نتایج تحلیل" },
  { value: "calls:audio:read", label: "پخش صوت تماس" },
  { value: "calls:transcript:read", label: "خواندن متن مکالمه" },
  { value: "contacts:read", label: "جست‌وجوی مخاطب با شماره" },
];
const DEFAULT_SCOPES = ["ingest:write", "module:sync"];

function parseCidrs(value: string): string[] {
  return value.split(/[\s,]+/).map((item) => item.trim()).filter(Boolean);
}

function toIsoOrNull(value: string): string | null {
  return value ? new Date(`${value}T23:59:59`).toISOString() : null;
}

function scopeLabels(scopes: string[]): string {
  return scopes.map((scope) => SCOPE_OPTIONS.find((option) => option.value === scope)?.label ?? scope).join("، ");
}

function formatLabel(format: string): string {
  if (format === "wav") return "WAV قدیمی";
  return format.toUpperCase();
}

const PASSWORD_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!#$%&()*+,-.:;<=>?@[]^_{|}~";

function strongPassword(): string {
  const bytes = new Uint8Array(64);
  crypto.getRandomValues(bytes);
  const groups = ["ABCDEFGHJKLMNPQRSTUVWXYZ", "abcdefghijkmnopqrstuvwxyz", "23456789", "!#$%&()*+,-.:;<=>?@[]^_{|}~"];
  const required = groups.map((group, index) => group[bytes[index] % group.length]);
  const rest = Array.from(bytes.slice(4, 32), (byte) => PASSWORD_ALPHABET[byte % PASSWORD_ALPHABET.length]);
  const characters = [...required, ...rest];
  for (let index = characters.length - 1; index > 0; index -= 1) {
    const swap = bytes[32 + (index % 32)] % (index + 1);
    [characters[index], characters[swap]] = [characters[swap], characters[index]];
  }
  return characters.join("");
}

function downloadText(filename: string, value: string): void {
  const url = URL.createObjectURL(new Blob([value], { type: "text/plain;charset=utf-8" }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

export default function ApiKeyManager({ keys, reload }: { keys: ApiKey[]; reload: () => Promise<void> }) {
  const notify = useToast();
  const [label, setLabel] = useState("");
  const [format, setFormat] = useState<ArchiveFormat>("gzip");
  const [protectedZip, setProtectedZip] = useState(false);
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [generated, setGenerated] = useState(false);
  const [confirmedCopy, setConfirmedCopy] = useState(false);
  const [created, setCreated] = useState<{ id: string; prefix: string; secret: string; archiveFormat: ArchiveFormat; password: string; title: string } | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [editing, setEditing] = useState<string | null>(null);
  const [exporting, setExporting] = useState<ApiKey | null>(null);
  const [exportSecret, setExportSecret] = useState("");
  const [exportPassword, setExportPassword] = useState("");
  const [editLabel, setEditLabel] = useState("");
  const [scopes, setScopes] = useState<string[]>(DEFAULT_SCOPES);
  const [expiresOn, setExpiresOn] = useState("");
  const [cidrText, setCidrText] = useState("");
  const [revokeCandidate, setRevokeCandidate] = useState<ApiKey | null>(null);
  const [revoking, setRevoking] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!created && !exporting && !revokeCandidate && !createOpen && !editing) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      if (revokeCandidate) setRevokeCandidate(null);
      else if (exporting) { setExporting(null); setExportSecret(""); setExportPassword(""); }
      else if (created) setCreated(null);
      else if (editing) { setEditing(null); resetSecretFields(); }
      else setCreateOpen(false);
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [created, exporting, revokeCandidate, createOpen, editing]);

  const editingKey = keys.find((item) => item.id === editing);
  const keepingExistingPassword = Boolean(
    editingKey?.archive_format === "zip"
      && editingKey.archive_password_configured
      && format === "zip"
      && protectedZip
      && !password,
  );
  const passwordValid = !protectedZip
    || keepingExistingPassword
    || (password.length >= 12 && password.length <= 128 && password === confirmation);
  const expiryValid = !expiresOn || expiresOn >= new Date().toISOString().slice(0, 10);
  const maySubmit = passwordValid && expiryValid && (!generated || confirmedCopy);
  const configs = useMemo(
    () => created ? {
      python: pythonAgentConfig(window.location.origin, created.secret, created.archiveFormat, created.password),
      freepbx: freePbxModuleConfig(window.location.origin, created.id, created.prefix, created.secret, created.archiveFormat, created.password),
    } : null,
    [created],
  );

  function resetSecretFields(): void {
    setPassword("");
    setConfirmation("");
    setGenerated(false);
    setConfirmedCopy(false);
    setShowPassword(false);
  }

  function generate(): void {
    const value = strongPassword();
    setPassword(value);
    setConfirmation(value);
    setGenerated(true);
    setConfirmedCopy(false);
    setShowPassword(true);
  }

  async function copyPassword(): Promise<void> {
    try {
      await navigator.clipboard.writeText(password);
      setConfirmedCopy(true);
      notify("رمز کپی شد.");
    } catch {
      notify("رمز کپی نشد. آن را دستی انتخاب و کپی کنید.", "error");
    }
  }

  function startEditing(key: ApiKey): void {
    setEditing(key.id);
    setEditLabel(key.label ?? "");
    setScopes(key.scopes);
    setExpiresOn(key.expires_at ? key.expires_at.slice(0, 10) : "");
    setCidrText(key.allowed_cidrs.join("\n"));
    setFormat(key.archive_format === "zip" ? "zip" : "gzip");
    setProtectedZip(key.archive_password_configured);
    resetSecretFields();
  }

  function closeExport(): void {
    setExporting(null);
    setExportSecret("");
    setExportPassword("");
  }

  async function submit(event: React.FormEvent): Promise<void> {
    event.preventDefault();
    setError(null);
    try {
      const archivePassword = format === "zip" && protectedZip ? password : null;
      const key = await request<ApiKeyCreated>("/v1/auth/api-keys", {
        method: "POST",
        body: {
          label: label || null,
          archive_format: format,
          archive_password: archivePassword,
          scopes,
          expires_at: toIsoOrNull(expiresOn),
          allowed_cidrs: parseCidrs(cidrText),
        },
      });
      setCreated({ id: key.id, prefix: key.key_prefix, secret: key.secret, archiveFormat: key.archive_format === "zip" ? "zip" : "gzip", password: archivePassword ?? "", title: "اطلاعات یک‌باره اتصال" });
      notify("کلید دسترسی ایجاد شد.");
      setCreateOpen(false);
      setLabel("");
      setScopes(DEFAULT_SCOPES);
      setExpiresOn("");
      setCidrText("");
      resetSecretFields();
      await reload();
    } catch (caught) {
      setError((caught as Error).message);
    }
  }

  async function updateKey(key: ApiKey, nextFormat: ArchiveFormat): Promise<void> {
    setError(null);
    try {
      const archivePassword = nextFormat === "zip" && protectedZip && password ? password : undefined;
      await request<ApiKey>(`/v1/auth/api-keys/${key.id}`, {
        method: "PATCH",
        body: {
          label: editLabel || null,
          archive_format: nextFormat,
          archive_password: archivePassword,
          remove_archive_password: nextFormat === "gzip" || (nextFormat === "zip" && !protectedZip),
          scopes,
          expires_at: toIsoOrNull(expiresOn),
          allowed_cidrs: parseCidrs(cidrText),
        },
      });
      setEditing(null);
      notify("کلید دسترسی به‌روزرسانی شد.");
      resetSecretFields();
      await reload();
    } catch (caught) {
      setError((caught as Error).message);
    }
  }

  async function rotateKey(key: ApiKey): Promise<void> {
    setError(null);
    try {
      const next = await request<ApiKeyCreated>(`/v1/auth/api-keys/${key.id}/rotate?grace_hours=24`, { method: "POST" });
      notify("کلید جایگزین ایجاد شد.");
      setCreated({ id: next.id, prefix: next.key_prefix, secret: next.secret, archiveFormat: next.archive_format === "zip" ? "zip" : "gzip", password: "", title: "کلید جایگزین؛ کلید قبلی تا ۲۴ ساعت دیگر معتبر است" });
      await reload();
    } catch (caught) {
      setError((caught as Error).message);
    }
  }

  async function revokeKey(): Promise<void> {
    if (!revokeCandidate) return;
    setError(null);
    setRevoking(true);
    try {
      await request<void>(`/v1/auth/api-keys/${revokeCandidate.id}`, { method: "DELETE" });
      notify("کلید دسترسی لغو شد.");
      await reload();
      setRevokeCandidate(null);
    } catch (caught) {
      setError((caught as Error).message);
    } finally {
      setRevoking(false);
    }
  }

  async function validateAndDownloadExisting(product: "freepbx" | "issabel" = "freepbx"): Promise<void> {
    if (!exporting || !exportSecret) return;
    setError(null);
    try {
      const headers: Record<string, string> = { Authorization: `Bearer ${exportSecret}` };
      if (exportPassword) headers["X-CBI-Archive-Password"] = exportPassword;
      const response = await fetch("/v1/ingest/config/validate", { method: "POST", headers });
      if (!response.ok) throw new Error("کلید، رمز ZIP یا تنظیم transport معتبر نیست.");
      const validation = await response.json() as { archive_format: string; archive_password_configured: boolean; archive_password_valid: boolean };
      if (validation.archive_format !== exporting.archive_format
        || validation.archive_password_configured !== exporting.archive_password_configured
        || !validation.archive_password_valid) {
        throw new Error("تنظیمات واردشده با کلید ذخیره‌شده مطابقت ندارد.");
      }
      downloadText(
        product === "issabel" ? "sedasanj-issabel-config.json" : "sedasanj-freepbx-config.json",
        (product === "issabel" ? issabelModuleConfig : freePbxModuleConfig)(window.location.origin, exporting.id, exporting.key_prefix, exportSecret, exporting.archive_format, exportPassword),
      );
      closeExport();
    } catch (caught) {
      setError((caught as Error).message);
    }
  }

  return (
    <div className="card integ-card integ-shell" aria-labelledby="integrations-title">
      <header className="integ-head">
        <div className="integ-head-copy">
          <h2 id="integrations-title" className="integ-title">کلیدهای اتصال مرکز تلفن</h2>
          <ul className="integ-facts">
            <li><Icon icon={keyIcon} className="h-3.5 w-3.5" aria-hidden="true" />هر کلید فرمت ارسال و دسترسی مستقل دارد.</li>
            <li><Icon icon={triangleAlertIcon} className="h-3.5 w-3.5" aria-hidden="true" />مقدار کلید و رمز ZIP پس از ثبت قابل بازیابی نیست.</li>
          </ul>
        </div>
        <div className="integ-head-actions">
          <span className={`integ-status ${keys.length ? "is-online" : "is-idle"}`}>
            {keys.length ? `${keys.length} کلید فعال` : "بدون کلید"}
          </span>
          <button type="button" className="btn" onClick={() => { setError(null); setCreateOpen(true); }}>کلید جدید</button>
        </div>
      </header>
      <div className="integ-body">
        <ErrorToast message={error} />

        <section className="integ-block">
          <div className="integ-block-head">
            <h3 className="integ-block-title">کلیدهای فعال <span className="integ-block-count">({keys.length})</span></h3>
          </div>
          <div className="integ-block-body">
            {keys.length === 0 ? (
              <div className="key-empty">
                <img className="panel-empty__art" src={EMPTY_STATE_ART} alt="" aria-hidden="true" />
                <strong>هنوز کلیدی نساخته‌اید</strong>
                <p>برای اتصال مرکز تلفن یک کلید بسازید؛ مقدار کلید فقط یک‌بار نمایش داده می‌شود.</p>
                <button type="button" className="btn" onClick={() => { setError(null); setCreateOpen(true); }}>ساخت کلید جدید</button>
              </div>
            ) : (
              <ul className="key-list">
                {keys.map((key) => (
                  <li key={key.id} className="key-row">
                    <span className="key-icon" aria-hidden="true"><Icon icon={keyIcon} className="h-4 w-4" /></span>
                    <div className="key-body">
                      <div className="key-head">
                        <strong>{key.label ?? "بدون برچسب"}</strong>
                        <span className="key-id" dir="ltr">{key.key_prefix}…</span>
                      </div>
                      <p className="key-meta">
                        <span>{formatLabel(key.archive_format)}</span>
                        <span>{key.archive_password_configured ? "رمز ZIP فعال" : "بدون رمز ZIP"}</span>
                        <span>{key.scopes.length} دسترسی: {scopeLabels(key.scopes)}</span>
                        {key.allowed_cidrs.length ? <span dir="ltr">IP: {key.allowed_cidrs.join(", ")}</span> : null}
                        <span>{key.expires_at ? `انقضا: ${new Date(key.expires_at).toLocaleDateString("fa-IR")}` : "بدون انقضا"}</span>
                        <span>{key.last_used_at ? `آخرین استفاده: ${new Date(key.last_used_at).toLocaleString("fa-IR")}` : "بدون استفاده"}</span>
                      </p>
                      <div className="key-actions">
                        <button type="button" className="key-action" onClick={() => startEditing(key)}>ویرایش</button>
                        <button type="button" className="key-action" onClick={() => { setExporting(key); setExportSecret(""); setExportPassword(""); }}>فایل تنظیمات</button>
                        <button type="button" className="key-action" onClick={() => void rotateKey(key)}>چرخش کلید</button>
                        <button type="button" className="key-action is-danger" onClick={() => setRevokeCandidate(key)}>لغو کلید</button>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>

      </div>

      {createOpen ? (
        <div
          className="integ-modal"
          role="presentation"
          onMouseDown={(event) => { if (event.target === event.currentTarget) setCreateOpen(false); }}
        >
          <div className="integ-modal-card is-wide" role="dialog" aria-modal="true" aria-labelledby="integ-create-title" dir="rtl">
            <div className="integ-modal-head">
              <div className="integ-modal-copy">
                <div className="integ-modal-title-row">
                  <h2 id="integ-create-title" className="integ-modal-title">کلید جدید</h2>
                </div>
                <p className="integ-modal-sub">برای هر مرکز تلفن یک کلید بسازید؛ مقدار کلید فقط یک‌بار و در پایان همین فرم نمایش داده می‌شود.</p>
              </div>
              <button type="button" className="integ-modal-close" aria-label="بستن" autoFocus onClick={() => setCreateOpen(false)}>
                <Icon icon={xIcon} className="h-4 w-4" />
              </button>
            </div>
            <div className="integ-modal-body">
              <form className="key-form key-form-flat" onSubmit={submit}>
                <div className="grid gap-3 md:grid-cols-2">
                  <label><span className="label">برچسب کلید</span><input className="input" value={label} onChange={(event) => setLabel(event.target.value)} placeholder="مثلاً مرکز تماس تهران" /></label>
                  <ArchiveFields format={format} setFormat={setFormat} protectedZip={protectedZip} setProtectedZip={setProtectedZip} password={password} setPassword={setPassword} confirmation={confirmation} setConfirmation={setConfirmation} showPassword={showPassword} setShowPassword={setShowPassword} generated={generated} confirmedCopy={confirmedCopy} generate={generate} copyPassword={copyPassword} />
                </div>
                <AccessFields scopes={scopes} setScopes={setScopes} expiresOn={expiresOn} setExpiresOn={setExpiresOn} cidrText={cidrText} setCidrText={setCidrText} />
                <div className="key-form-foot">
                  <p>{scopes.length === 0 ? "حداقل یک دسترسی انتخاب کنید." : `${scopes.length} دسترسی انتخاب شده است.`}</p>
                  <div className="key-form-actions">
                    <button className="btn" disabled={!maySubmit || scopes.length === 0}>ایجاد کلید جدید</button>
                    <button type="button" className="btn-ghost" onClick={() => setCreateOpen(false)}>انصراف</button>
                  </div>
                </div>
              </form>
            </div>
          </div>
        </div>
      ) : null}

      {editing && editingKey ? (
        <div
          className="integ-modal"
          role="presentation"
          onMouseDown={(event) => { if (event.target === event.currentTarget) { setEditing(null); resetSecretFields(); } }}
        >
          <div className="integ-modal-card is-wide" role="dialog" aria-modal="true" aria-labelledby="integ-edit-title" dir="rtl">
            <div className="integ-modal-head">
              <div className="integ-modal-copy">
                <div className="integ-modal-title-row">
                  <h2 id="integ-edit-title" className="integ-modal-title">ویرایش کلید</h2>
                  <span className="key-id" dir="ltr">{editingKey.key_prefix}…</span>
                </div>
                <p className="integ-modal-sub">برچسب، فرمت ارسال و دسترسی‌ها تغییر می‌کنند؛ خود کلید ثابت می‌ماند و رمز ZIP فقط با مقدار جدید جایگزین می‌شود.</p>
              </div>
              <button type="button" className="integ-modal-close" aria-label="بستن" autoFocus onClick={() => { setEditing(null); resetSecretFields(); }}>
                <Icon icon={xIcon} className="h-4 w-4" />
              </button>
            </div>
            <div className="integ-modal-body">
              <div className="key-form key-form-flat">
                <label><span className="label">برچسب کلید</span><input className="input" value={editLabel} onChange={(event) => setEditLabel(event.target.value)} placeholder="مثلاً مرکز تماس تهران" /></label>
                <ArchiveFields format={format} setFormat={setFormat} protectedZip={protectedZip} setProtectedZip={setProtectedZip} password={password} setPassword={setPassword} confirmation={confirmation} setConfirmation={setConfirmation} showPassword={showPassword} setShowPassword={setShowPassword} generated={generated} confirmedCopy={confirmedCopy} generate={generate} copyPassword={copyPassword} passwordOptional={keepingExistingPassword} />
                <AccessFields scopes={scopes} setScopes={setScopes} expiresOn={expiresOn} setExpiresOn={setExpiresOn} cidrText={cidrText} setCidrText={setCidrText} />
                <div className="key-form-foot">
                  <p>{scopes.length === 0 ? "حداقل یک دسترسی انتخاب کنید." : `${scopes.length} دسترسی انتخاب شده است.`}</p>
                  <div className="key-form-actions">
                    <button type="button" className="btn" disabled={!maySubmit || scopes.length === 0} onClick={() => void updateKey(editingKey, format)}>ذخیره تغییرات</button>
                    <button type="button" className="btn-ghost" onClick={() => { setEditing(null); resetSecretFields(); }}>انصراف</button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      ) : null}

      {created ? (
        <div
          className="integ-modal"
          role="presentation"
          onMouseDown={(event) => { if (event.target === event.currentTarget) setCreated(null); }}
        >
          <div className="integ-modal-card" role="dialog" aria-modal="true" aria-labelledby="integ-secret-title" dir="rtl">
            <div className="integ-modal-head">
              <div className="integ-modal-copy">
                <div className="integ-modal-title-row">
                  <h2 id="integ-secret-title" className="integ-modal-title">{created.title}</h2>
                </div>
                <p className="integ-modal-sub">این اطلاعات فقط همین یک‌بار نمایش داده می‌شود؛ پیش از بستن، فایل تنظیمات را دانلود یا مقدار کلید را کپی کنید.</p>
              </div>
              <button type="button" className="integ-modal-close" aria-label="بستن" autoFocus onClick={() => setCreated(null)}>
                <Icon icon={xIcon} className="h-4 w-4" />
              </button>
            </div>
            <div className="integ-modal-body">
              <div className="integ-secret-block">
                <div>
                  <p className="pair-label">کلید API</p>
                  <code dir="ltr">{created.secret}</code>
                </div>
                {created.password ? (
                  <div>
                    <p className="pair-label">رمز ZIP</p>
                    <code dir="ltr">{created.password}</code>
                  </div>
                ) : null}
              </div>
              <div className="integ-modal-foot">
                <button type="button" className="btn" onClick={() => configs && downloadText("sedasanj-freepbx-config.json", configs.freepbx)}>دانلود FreePBX</button>
                <button type="button" className="btn-ghost" onClick={() => created && downloadText("sedasanj-issabel-config.json", issabelModuleConfig(window.location.origin, created.id, created.prefix, created.secret, created.archiveFormat, created.password))}>ایزابل</button>
                <button type="button" className="btn-ghost" onClick={() => configs && downloadText("cbi-agent.toml", configs.python)}>Python Agent</button>
                <button type="button" className="btn-ghost" onClick={() => configs && void navigator.clipboard.writeText(configs.freepbx)}>کپی تنظیمات</button>
                <button type="button" className="btn-ghost integ-modal-done" onClick={() => setCreated(null)}>بستن</button>
              </div>
            </div>
          </div>
        </div>
      ) : null}

      {exporting ? (
        <div
          className="integ-modal"
          role="presentation"
          onMouseDown={(event) => { if (event.target === event.currentTarget) closeExport(); }}
        >
          <div className="integ-modal-card" role="dialog" aria-modal="true" aria-labelledby="integ-export-title" dir="rtl">
            <div className="integ-modal-head">
              <div className="integ-modal-copy">
                <div className="integ-modal-title-row">
                  <h2 id="integ-export-title" className="integ-modal-title">فایل تنظیمات مرکز تلفن</h2>
                  <span className="pair-timer" dir="ltr">{exporting.key_prefix}…</span>
                </div>
                <p className="integ-modal-sub">secret فعلی فقط برای اعتبارسنجی مستقیم کلید استفاده می‌شود و در حساب شما ذخیره یا بازیابی نمی‌شود.</p>
              </div>
              <button type="button" className="integ-modal-close" aria-label="بستن" autoFocus onClick={closeExport}>
                <Icon icon={xIcon} className="h-4 w-4" />
              </button>
            </div>
            <div className="integ-modal-body">
              <div className="grid gap-2 md:grid-cols-2">
                <div><label htmlFor="export-api-key"><span className="label">کلید API</span></label><PasswordInput id="export-api-key" className="input" dir="ltr" value={exportSecret} onChange={(event) => setExportSecret(event.target.value)} placeholder="sk_live_…" autoComplete="off" autoFocus /></div>
                {exporting.archive_password_configured ? (
                  <div><label htmlFor="export-archive-password"><span className="label">رمز فعلی ZIP</span></label><PasswordInput id="export-archive-password" className="input" dir="ltr" value={exportPassword} onChange={(event) => setExportPassword(event.target.value)} autoComplete="off" /></div>
                ) : null}
              </div>
              <div className="integ-modal-foot">
                <button type="button" className="btn" disabled={!exportSecret || (exporting.archive_password_configured && !exportPassword)} onClick={() => void validateAndDownloadExisting()}>دانلود FreePBX</button>
                <button type="button" className="btn-ghost" disabled={!exportSecret || (exporting.archive_password_configured && !exportPassword)} onClick={() => void validateAndDownloadExisting("issabel")}>دانلود ایزابل</button>
                <button type="button" className="btn-ghost integ-modal-done" onClick={closeExport}>انصراف</button>
              </div>
            </div>
          </div>
        </div>
      ) : null}

      <ConfirmDialog
        open={Boolean(revokeCandidate)}
        title="لغو کلید اتصال"
        description={`با لغو کلید ${revokeCandidate?.key_prefix ?? ""}…، اتصال مراکز تلفنی که از آن استفاده می‌کنند قطع می‌شود. برای اتصال دوباره باید کلید جدید بسازید.`}
        confirmLabel="لغو کلید"
        destructive
        busy={revoking}
        onConfirm={() => void revokeKey()}
        onCancel={() => setRevokeCandidate(null)}
      />
    </div>
  );
}

type ArchiveFieldsProps = {
  format: ArchiveFormat; setFormat: (value: ArchiveFormat) => void; protectedZip: boolean; setProtectedZip: (value: boolean) => void;
  password: string; setPassword: (value: string) => void; confirmation: string; setConfirmation: (value: string) => void;
  showPassword: boolean; setShowPassword: (value: boolean) => void; generated: boolean; confirmedCopy: boolean;
  generate: () => void; copyPassword: () => Promise<void>; passwordOptional?: boolean;
};

function ArchiveFields(props: ArchiveFieldsProps) {
  return <div className="space-y-3 md:col-span-2">
    <label><span className="label">فرمت ارسالی agent</span><select className="input" value={props.format} onChange={(event) => { const value = event.target.value as ArchiveFormat; props.setFormat(value); if (value === "gzip") props.setProtectedZip(false); }}><option value="gzip">GZIP — سریع و بدون رمز</option><option value="zip">ZIP — با امکان رمز AES-256</option></select></label>
    {props.format === "zip" ? <><ToggleSwitch checked={props.protectedZip} onChange={props.setProtectedZip} label="ZIP با رمز AES-256" labelClassName="text-sm" />{props.protectedZip ? <div className="grid gap-2 md:grid-cols-2">{props.passwordOptional ? <p className="text-xs text-slate-500 md:col-span-2">برای حفظ رمز فعلی، فیلدها را خالی بگذارید.</p> : null}<input className="input" dir="ltr" type={props.showPassword ? "text" : "password"} minLength={12} maxLength={128} value={props.password} onChange={(event) => props.setPassword(event.target.value)} placeholder={props.passwordOptional ? "رمز جدید (اختیاری)" : "رمز ۱۲ تا ۱۲۸ کاراکتر"} /><input className="input" dir="ltr" type={props.showPassword ? "text" : "password"} value={props.confirmation} onChange={(event) => props.setConfirmation(event.target.value)} placeholder="تکرار رمز" /><div className="flex flex-wrap gap-2 md:col-span-2"><button type="button" className="btn-ghost" onClick={props.generate}>تولید رمز قوی</button><button type="button" className="btn-ghost" onClick={() => void props.copyPassword()} disabled={!props.password}>کپی رمز</button><button type="button" className="btn-ghost" onClick={() => props.setShowPassword(!props.showPassword)}>{props.showPassword ? "مخفی‌کردن" : "نمایش رمز"}</button></div>{props.generated && !props.confirmedCopy ? <p className="text-xs text-amber-700 md:col-span-2">برای فعال‌شدن ذخیره، رمز تولیدشده را کپی کنید.</p> : null}</div> : null}</> : null}
  </div>;
}

type AccessFieldsProps = {
  scopes: string[]; setScopes: (value: string[]) => void; expiresOn: string; setExpiresOn: (value: string) => void;
  cidrText: string; setCidrText: (value: string) => void;
};

function AccessFields(props: AccessFieldsProps) {
  return <div className="key-fields">
    <section className="key-field">
      <h4>دسترسی‌های کلید</h4>
      <div className="scope-grid">
        {SCOPE_OPTIONS.map((option) => {
          const on = props.scopes.includes(option.value);
          return (
            <div key={option.value} className={`scope-tile${on ? " is-on" : ""}`}>
              <ToggleSwitch
                checked={on}
                onChange={(next) => props.setScopes(next ? [...props.scopes, option.value] : props.scopes.filter((item) => item !== option.value))}
                label={option.label}
                labelClassName="text-sm"
              />
            </div>
          );
        })}
      </div>
    </section>
    <section className="key-field">
      <h4>محدودیت‌ها <small>(اختیاری)</small></h4>
      <div className="grid gap-3 md:grid-cols-2">
        <div><span className="label">تاریخ انقضا (شمسی)</span><JalaliDatePicker square value={props.expiresOn} onChange={props.setExpiresOn} placeholder="بدون انقضا" />{props.expiresOn && props.expiresOn < new Date().toISOString().slice(0, 10) ? <p className="field-hint text-rose-700" role="alert">تاریخ انقضا نباید گذشته باشد.</p> : null}</div>
        <label><span className="label">IPهای مجاز (هر خط یک آدرس یا CIDR)</span><textarea className="input" dir="ltr" rows={2} value={props.cidrText} onChange={(event) => props.setCidrText(event.target.value)} placeholder="203.0.113.10" /></label>
      </div>
    </section>
  </div>;
}
