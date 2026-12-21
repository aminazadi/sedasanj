import { useToast } from "@cbi/web-shared/components/Toast";
import { DataTable } from "./DataTable";
import { useEffect, useState } from "react";
import { hintLabel, watchBridge, type Presence } from "./voice/bridge";
import { SkeletonTable, type SkeletonColumn } from "@cbi/web-shared/components/Skeleton";
import { useResource } from "@cbi/web-shared/lib/useResource";
import { fmt, query, request } from "../api";
import SearchSelect from "./SearchSelect";
import { Empty, ErrorBox } from "./Widgets";
import type { ContactPage, Page, PbxExtension, User } from "../types";

const COLUMNS: SkeletonColumn[] = [
  { label: "داخلی", width: "5rem", dir: "ltr" },
  { label: "نام در FreePBX", width: "9rem" },
  { label: "مخاطب دفترچه تلفن", width: "12rem" },
  { label: "اپراتور", width: "12rem" },
];

interface Options {
  contacts: ContactPage["items"];
  operators: User[];
}

/** Lists PBX extensions synced from the FreePBX module and links each to a contact/operator. */
export default function ExtensionsPanel({ canEdit }: { canEdit: boolean }) {
  const notify = useToast();
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const extensions = useResource<PbxExtension[]>((signal) => request<PbxExtension[]>("/v1/extensions", { signal }), []);
  const options = useResource<Options>(async (signal) => {
    if (!canEdit) return { contacts: [], operators: [] };
    const [contacts, users] = await Promise.all([
      request<ContactPage>(`/v1/contacts${query({ limit: 100 })}`, { signal }),
      request<Page<User>>("/v1/auth/users?limit=100&offset=0", { signal }),
    ]);
    return { contacts: contacts.items, operators: users.items.filter((user) => user.role === "operator") };
  }, [canEdit]);

  async function assign(row: PbxExtension, field: "contact_id" | "user_id", value: string) {
    setBusyId(row.id);
    setError(null);
    try {
      await request<PbxExtension>(`/v1/extensions/${row.id}`, { method: "PATCH", body: { [field]: value || null } });
      notify("انتساب داخلی به‌روزرسانی شد.");
      extensions.reload({ silent: true });
      if (field === "user_id") voice.reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "اختصاص داخلی انجام نشد؛ دوباره تلاش کنید.");
    } finally {
      setBusyId(null);
    }
  }

  const voice = useResource<string[]>((signal) => canEdit
    ? request<string[]>("/v1/voice/operators", { signal })
    : Promise.resolve([]), [canEdit]);

  async function toggleVoice(row: PbxExtension, enabled: boolean) {
    if (!row.user_id) return;
    setBusyId(row.id);
    setError(null);
    try {
      await request(`/v1/extensions/${row.id}/voice`, {
        method: "PATCH", body: enabled ? { enabled, user_id: row.user_id } : { enabled },
      });
      voice.reload();
      notify(enabled ? "مجوز تلفن مرورگر صادر شد. تماس به اتصال دروازه نیاز دارد." : "مجوز تلفن مرورگر لغو شد.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "تغییر مجوز انجام نشد؛ اتصال مرکز تلفن را بررسی کنید.");
    } finally {
      setBusyId(null);
    }
  }

  const rows = extensions.data ?? [];
  const [presence, setPresence] = useState<Presence | null>();
  const enabled = (row: PbxExtension) => canEdit && !voice.loading && !voice.error && row.user_id && voice.data?.includes(row.user_id);
  const needsPresence = rows.some(enabled);
  useEffect(() => {
    if (!needsPresence) return setPresence(undefined);
    return watchBridge(signal => request<Presence>("/v1/voice/presence", { signal }), setPresence, 3000);
  }, [needsPresence]);
  const contactOptions = options.data?.contacts ?? [];
  const operatorOptions = options.data?.operators ?? [];
  const contactList = contactOptions.map((item) => ({ value: item.id, label: item.name, keywords: item.phone_number }));
  const operatorOptionList = operatorOptions.map((item) => ({ value: item.id, label: item.display_name ?? item.email, keywords: item.email }));

  /** Keeps the current contact selectable even when it is outside the loaded page of options. */
  function contactOptionsFor(row: PbxExtension) {
    if (row.contact_id && row.contact_name && !contactOptions.some((item) => item.id === row.contact_id)) {
      return [{ value: row.contact_id, label: row.contact_name }, ...contactList];
    }
    return contactList;
  }

  return (
    <div className="card space-y-3">
      <div>
        <h2 className="font-bold">داخلی‌ها</h2>
        <p className="section-hint">
          داخلی‌ها از ماژول FreePBX (دکمهٔ «همگام‌سازی داخلی‌ها») می‌آیند. تماس بین دو داخلی «داخلی» ثبت می‌شود و نام مخاطب یا اپراتور کنار شمارهٔ داخلی نمایش داده می‌شود.
        </p>
      </div>
      <ErrorBox message={extensions.error} />
      <ErrorBox message={voice.error} />
      <ErrorBox message={error} transient />
      {extensions.loading && !extensions.data ? (
        <SkeletonTable columns={COLUMNS} rows={4} />
      ) : rows.length === 0 ? (
        <Empty>هنوز داخلی‌ای همگام نشده؛ در صفحهٔ ماژول FreePBX دکمهٔ «Sync extensions» را بزنید.</Empty>
      ) : (
        <DataTable tableId="extensionspanel_0" className="table" dir="rtl">
          <thead>
            <tr>{COLUMNS.map((column, index) => <th key={index}>{column.label}</th>)}</tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id}>
                <td dir="ltr" className="font-bold">
                  {fmt.digits(row.extension)}
                  {enabled(row) && (
                    <div dir="rtl" className="text-xs font-normal">
                      وضعیت در مرکز تلفن: {hintLabel(presence?.states?.[row.extension])}
                    </div>
                  )}
                </td>
                <td>{row.pbx_name ?? "—"}</td>
                <td>
                  {canEdit ? (
                    <SearchSelect
                      ariaLabel={`مخاطب داخلی ${row.extension}`}
                      emptyLabel="بدون مخاطب"
                      searchPlaceholder="جستجوی مخاطب…"
                      options={contactOptionsFor(row)}
                      value={row.contact_id ?? ""}
                      disabled={busyId === row.id}
                      onChange={(value) => void assign(row, "contact_id", value)}
                    />
                  ) : (row.contact_name ?? "—")}
                </td>
                <td>
                  {canEdit ? (
                    <SearchSelect
                      ariaLabel={`اپراتور داخلی ${row.extension}`}
                      emptyLabel="بدون اپراتور"
                      searchPlaceholder="جستجوی اپراتور…"
                      options={operatorOptionList}
                      value={row.user_id ?? ""}
                      disabled={busyId === row.id}
                      onChange={(value) => void assign(row, "user_id", value)}
                    />
                  ) : (row.user_name ?? "—")}
                  {canEdit && row.user_id && voice.data && (
                    <label className="mt-2 flex items-center gap-2 text-sm">
                      <input type="checkbox" aria-label={`مجوز تلفن مرورگر داخلی ${row.extension}`}
                        disabled={busyId === row.id || voice.loading || (!!row.owner_conflict && !voice.data.includes(row.user_id))}
                        checked={voice.data.includes(row.user_id)}
                        onChange={(event) => void toggleVoice(row, event.target.checked)} />
                      مجوز تلفن مرورگر
                    </label>
                  )}
                  {row.owner_conflict ? (
                    <p className="field-hint">انتساب متعارض است. داخلی ثبت‌شده در تنظیمات اپراتورها را بررسی کنید.</p>
                  ) : null}
                </td>
              </tr>
            ))}
          </tbody>
        </DataTable>
      )}
    </div>
  );
}
