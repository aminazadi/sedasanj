import { ErrorToast, useOptionalToast } from "@cbi/web-shared/components/Toast";
import { useEffect, useState } from "react";
import { ApiError, fmt, request } from "../api";
import type { User } from "../types";
import FormDialog from "./FormDialog";
import OperatorExtensionInput from "./OperatorExtensionInput";
import PanelAccessEditor from "./PanelAccessEditor";

type UserFields = Pick<User, "display_name" | "mobile_number" | "extension" | "role">;

export default function EditOrganizationUser({ userId, onClose, onSaved }: {
  userId: string;
  onClose: () => void;
  onSaved: () => Promise<void>;
}) {
  const notify = useOptionalToast();
  const [user, setUser] = useState<User | null>(null);
  const [fields, setFields] = useState<UserFields | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [numberError, setNumberError] = useState<string | null>(null);
  const [newEmail, setNewEmail] = useState("");
  const [accountNote, setAccountNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [permissions, setPermissions] = useState<string[] | null>(null);
  const path = `/v1/auth/users/${encodeURIComponent(userId)}`;

  useEffect(() => {
    let active = true;
    void request<User>(path).then((member) => {
      if (!active) return;
      setUser(member);
      setPermissions(member.panel_permissions ?? null);
      setFields({
        role: member.role,
        display_name: member.display_name,
        mobile_number: member.mobile_number,
        extension: member.extension,
      });
    }).catch(() => {
      if (active) setError("بارگیری کاربر ممکن نشد. پنجره را ببندید و دوباره تلاش کنید.");
    });
    return () => { active = false; };
  }, [path]);

  function edit(field: keyof UserFields, value: string) {
    setFields((previous) => previous && { ...previous, [field]: value });
    if (field !== "display_name") setNumberError(null);
  }

  async function save() {
    if (!fields || !user || busy) return;
    const body = {
      role: fields.role,
      panel_permissions: permissions,
      display_name: fields.display_name?.trim() || null,
      mobile_number: fields.mobile_number?.trim() || null,
      extension: fields.extension?.trim() || null,
    };
    if (body.role === "operator" && !body.mobile_number && !body.extension) {
      setNumberError("برای اپراتور شماره موبایل یا شماره داخلی وارد کنید.");
      return;
    }
    setBusy(true);
    setError(null);
    setNumberError(null);
    try {
      await request<User>(path, { method: "PATCH", body });
      notify?.("اطلاعات کاربر ذخیره شد.");
      await onSaved();
      onClose();
    } catch (err) {
      if (err instanceof ApiError && err.code === "conflict_idempotency") {
        setNumberError("این موبایل یا داخلی به کاربر دیگری اختصاص دارد. شماره دیگری وارد کنید.");
      } else if (err instanceof ApiError && err.code === "invalid_request") {
        setNumberError("شماره موبایل یا داخلی معتبر وارد کنید.");
      } else if (err instanceof ApiError && err.code === "quota_exceeded") {
        setError("ظرفیت اپراتورهای پلن تکمیل است؛ از بخش اشتراک ظرفیت را افزایش دهید.");
      } else if (err instanceof ApiError && err.code === "primary_admin_protected") {
        setError("مدیر اصلی سازمان محافظت شده است؛ برای تغییر نقش یا دسترسی، کاربر دیگری را انتخاب کنید.");
      } else if (err instanceof ApiError && err.code === "panel_access_denied") {
        setError("فقط دسترسی‌هایی را می‌توانید واگذار کنید که خودتان دارید؛ از مدیر سازمان بخواهید بررسی کند.");
      } else if (err instanceof ApiError && err.code === "forbidden") {
        setError("اجازهٔ ویرایش کاربران را ندارید؛ از مدیر سازمان بخواهید اقدام کند.");
      } else {
        setError("ذخیرهٔ اطلاعات ممکن نشد. دوباره تلاش کنید.");
      }
    } finally {
      setBusy(false);
    }
  }

  async function sendAccountLink(action: "email-change" | "password-reset") {
    if (busy) return;
    const email = newEmail.trim();
    if (action === "email-change" && !email) return;
    setBusy(true);
    setError(null);
    setAccountNote("");
    try {
      await request<void>(`${path}/${action}`, {
        method: "POST",
        ...(action === "email-change" ? { body: { email } } : {}),
      });
      const message = action === "email-change"
        ? "پیوند تأیید به ایمیل جدید ارسال شد."
        : "پیوند بازنشانی به ایمیل فعلی کاربر ارسال شد.";
      if (notify) notify(message);
      else setAccountNote(message);
      setNewEmail("");
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <FormDialog open wide title="ویرایش کاربر" submitLabel="ذخیره" busy={busy}
      error={error} submitDisabled={!fields} onClose={onClose} onSubmit={() => void save()}>
      {user && fields ? <>
        <p dir="ltr">{user.email}</p>
        <label>
          <span>نقش و سطح دسترسی</span>
          <select value={fields.role} disabled={busy || user.is_primary_admin}
            onChange={(event) => edit("role", event.target.value)}>
            <option value="org_admin">مدیر سازمان</option>
            <option value="operator">اپراتور</option>
            <option value="viewer">بیننده</option>
          </select>
        </label>
        {fields.role === "operator" ? <p>اپراتور به تماس‌های مرتبط با موبایل یا داخلی خودش دسترسی دارد؛ حداقل یکی از این شماره‌ها را وارد کنید.</p> : null}
        {user.is_primary_admin ? <p role="status">مدیر اصلی سازمان؛ نقش و دسترسی این حساب قابل تغییر نیست.</p> : null}
        <PanelAccessEditor role={fields.role} value={permissions} onChange={setPermissions} disabled={busy || user.is_primary_admin} />
        <label>
          <span>نام نمایشی</span>
          <input value={fields.display_name ?? ""} maxLength={120} disabled={busy}
            onChange={(event) => edit("display_name", event.target.value)} />
        </label>
        <label>
          <span>شماره موبایل</span>
          <input value={fields.mobile_number ?? ""} dir="ltr" inputMode="tel" disabled={busy}
            aria-invalid={Boolean(numberError)} aria-describedby={numberError ? "edit-member-number-error" : undefined}
            onChange={(event) => edit("mobile_number", fmt.latinDigits(event.target.value))} />
        </label>
        <OperatorExtensionInput value={fields.extension ?? ""} disabled={busy}
          invalid={Boolean(numberError)} errorId={numberError ? "edit-member-number-error" : undefined}
          onChange={value => edit("extension", value)} />
        <ErrorToast message={numberError} />
        {numberError ? <p id="edit-member-number-error" className="demo-error" role={notify ? undefined : "alert"}>{numberError}</p> : null}
        {user.role !== "org_admin" ? <>
        <label>
          <span>ایمیل جدید برای ارسال پیوند تأیید</span>
          <input dir="ltr" inputMode="email" value={newEmail} disabled={busy}
            onChange={(event) => setNewEmail(event.target.value)} />
        </label>
        <button type="button" className="btn-ghost" disabled={busy || !newEmail.trim()}
          onClick={() => void sendAccountLink("email-change")}>ارسال پیوند تأیید ایمیل</button>
        </> : null}
        <button type="button" className="btn-ghost" disabled={busy}
          onClick={() => void sendAccountLink("password-reset")}>ارسال پیوند بازنشانی گذرواژه</button>
        {accountNote ? <p role="status">{accountNote}</p> : null}
      </> : error ? null : <p role="status">در حال بارگیری اطلاعات کاربر…</p>}
    </FormDialog>
  );
}
