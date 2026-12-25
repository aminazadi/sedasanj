import ApiPricing from "../components/ApiPricing";
import { useToast } from "../components/Toast";
import { SectionNav, useSection } from "../components/SectionNav";
import { DataTable } from "../components/DataTable";
import { useTablePageSize, useTableOffset } from "../lib/useTablePagination";
import { useCallback, useEffect, useState } from "react";
import AiInstructionsEditor, { type AiInstructions } from "@cbi/web-shared/components/AiInstructionsEditor";
import { Link, useParams } from "react-router-dom";
import { fmt, request } from "../api";
import { Empty, ErrorBox, Loading, Pagination, Stat } from "../components/Widgets";
import type { LedgerEntry, Page, TenantDetail, TenantUser } from "../types";

function TenantAiInstructions({ tenantId }: { tenantId: string }) {
  const notify = useToast();
  const path = `/v1/admin/tenants/${tenantId}/ai-instructions`;
  const load = useCallback(() => request<AiInstructions>(path), [path]);
  const save = useCallback(
    (changes: Partial<Pick<AiInstructions, "coach" | "meeting" | "contact_summary">>) =>
      request<AiInstructions>(path, { method: "PUT", body: changes }),
    [path],
  );
  return <AiInstructionsEditor load={load} save={save} audience="staff" onFeedback={notify} />;
}

const SECTIONS = [
  ["overview", "خلاصه"], ["users", "کاربران"], ["billing", "اشتراک و اعتبار"], ["settings", "تنظیمات"],
] as const;
const LABELS: Record<string, string> = {
  expired: "منقضی‌شده", active: "فعال", trial: "آزمایشی", monthly: "ماهانه", yearly: "سالانه",
  monthly_plan: "اعتبار ماهانه پلن", expiration: "انقضای اعتبار", subscription_credit: "اعتبار اشتراک",
};
const label = (value: unknown) => LABELS[String(value)] ?? String(value);

export default function TenantDetailPage() {
  const tab = useSection(SECTIONS);
  const [limit] = useTablePageSize();
  const [userOffset, setUserOffset] = useTableOffset("user_offset");
  const [userPage, setUserPage] = useState<Page<TenantUser> | null>(null);
  const [ledgerOffset, setLedgerOffset] = useTableOffset("ledger_offset");
  const [ledgerTotal, setLedgerTotal] = useState(0);
  const { tenantId } = useParams<{ tenantId: string }>();
  const [tenant, setTenant] = useState<TenantDetail | null>(null);
  const [ledger, setLedger] = useState<LedgerEntry[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const notify = useToast();
  const [topup, setTopup] = useState({ minutes: 100, toman: "", note: "" });
  const [tokenBudget, setTokenBudget] = useState<{ unlimited: boolean; limit: number; used: number; plan_remaining: number; topup_remaining: number; unavailable_events: number } | null>(null);
  const [tokenGrant, setTokenGrant] = useState({ tokens: "", note: "" });
  const [tokenKey, setTokenKey] = useState(() => crypto.randomUUID());
  const [settingsDraft, setSettingsDraft] = useState<
    Pick<TenantDetail, "max_concurrent_jobs" | "audio_retention_days" | "call_asr_mode" | "call_asr_profile">
  >({ max_concurrent_jobs: 0, audio_retention_days: 0, call_asr_mode: "inherit", call_asr_profile: "inherit" });
  const [savingSettings, setSavingSettings] = useState(false);
  const [commerce, setCommerce] = useState<{subscriptions:Array<Record<string,unknown>>;orders:Array<Record<string,unknown>>;credit_grants:Array<Record<string,unknown>>;reservations:Array<Record<string,unknown>>;assistant_messages_total:number;audit:Array<Record<string,unknown>>}|null>(null);

  async function reload() {
    try {
      const [detail, userData, entries, commerceData] = await Promise.all([
        request<TenantDetail>(`/v1/admin/tenants/${tenantId}`),
        request<Page<TenantUser>>(`/v1/admin/tenants/${tenantId}/users?limit=${limit}&offset=${userOffset}`),
        request<Page<LedgerEntry>>(`/v1/admin/tenants/${tenantId}/ledger?limit=${limit}&offset=${ledgerOffset}`),
        request<{subscriptions:Array<Record<string,unknown>>;orders:Array<Record<string,unknown>>;credit_grants:Array<Record<string,unknown>>;reservations:Array<Record<string,unknown>>;assistant_messages_total:number;audit:Array<Record<string,unknown>>}>(`/v1/admin/commerce/tenants/${tenantId}`),
      ]);
      setTenant(detail);
      request<typeof tokenBudget>(`/v1/admin/tenants/${tenantId}/token-budget`).then(setTokenBudget).catch(() => setTokenBudget(null));
      setUserPage(userData);
      setLedger(entries.items);
      setLedgerTotal(entries.total);
      setCommerce(commerceData);
      setSettingsDraft({
        max_concurrent_jobs: detail.max_concurrent_jobs,
        audio_retention_days: detail.audio_retention_days,
        call_asr_mode: detail.call_asr_mode,
        call_asr_profile: detail.call_asr_profile,
      });
    } catch (err) {
      setLoadError((err as Error).message);
    }
  }

  useEffect(() => {
    void reload();
  }, [limit, ledgerOffset, tenantId, userOffset]);

  async function setStatus(action: "suspend" | "activate") {
    try {
      await request(`/v1/admin/tenants/${tenantId}/${action}`, { method: "POST" });
      notify(action === "suspend" ? "سازمان تعلیق شد." : "سازمان دوباره فعال شد.");
      await reload();
    } catch (err) {
      notify((err as Error).message, "error");
    }
  }

  async function submitTokenGrant(event: React.FormEvent) {
    event.preventDefault();

    try {
      await request(`/v1/admin/tenants/${tenantId}/token-grants`, {
        method: "POST",
        retry: false,
        body: { tokens: Number(fmt.latinDigits(tokenGrant.tokens)), note: tokenGrant.note, idempotency_key: tokenKey },
      });
      notify("توکن اضافه شد.");
      setTokenGrant({ tokens: "", note: "" });
      setTokenKey(crypto.randomUUID());
      await reload();
    } catch (err) {
      notify((err as Error).message, "error");
    }
  }

  async function submitTopup(event: React.FormEvent) {
    event.preventDefault();

    try {
      await request(`/v1/admin/tenants/${tenantId}/topups`, {
        method: "POST",
        body: {
          minutes: topup.minutes,
          toman: topup.toman === "" ? null : Number(topup.toman),
          note: topup.note || null,
          idempotency_key: `admin-topup:${tenantId}:${Date.now()}`,
        },
      });
      notify("شارژ اعمال شد.");
      setTopup({ minutes: 100, toman: "", note: "" });
      await reload();
    } catch (err) {
      notify((err as Error).message, "error");
    }
  }

  async function patchTenant(body: Record<string, unknown>) {
    setSavingSettings(true);

    try {
      await request(`/v1/admin/tenants/${tenantId}`, { method: "PATCH", body });
      notify("تنظیمات سازمان ذخیره شد.");
      await reload();
    } catch (err) {
      notify((err as Error).message, "error");
    } finally {
      setSavingSettings(false);
    }
  }

  if (!tenant) return loadError ? <ErrorBox message={loadError} /> : <Loading />;

  return (
    <div className="space-y-4">
      {tenantId && <ApiPricing key={tenantId} tenant={tenantId} />}
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-bold">{tenant.name}</h1>
        <div className="flex gap-2">
          {tenant.status === "active" ? (
            <button className="btn-ghost text-rose-700" onClick={() => void setStatus("suspend")}>
              تعلیق
            </button>
          ) : (
            <button className="btn-ghost" onClick={() => void setStatus("activate")}>
              فعال‌سازی
            </button>
          )}
          <Link className="btn-ghost" to="/tenants">
            بازگشت
          </Link>
        </div>
      </div>

      <SectionNav sections={SECTIONS} active={tab} />
      <div hidden={tab !== "overview"}><div className="space-y-4">
      <div className="grid gap-4 md:grid-cols-4">
        <Stat title="اعتبار" value={fmt.toman(tenant.balance_toman)} />
        <Stat title="اعتبار دقیقه" value={fmt.minutes(tenant.balance_seconds)} />
        <Stat title="کل تماس‌ها" value={fmt.int(tenant.calls_total)} />
        <Stat title="دقیقه رایگان ماهانه" value={fmt.int(tenant.plan_monthly_minutes ?? 0)} />
      </div>

      {tokenBudget ? (
        <form className="card grid gap-3 md:grid-cols-4" onSubmit={submitTokenGrant}>
          <h2 className="font-bold md:col-span-4">توکن هوش مصنوعی این ماه</h2>
          <Stat title="مصرف" value={fmt.int(tokenBudget.used)} />
          <Stat title="سقف پلن" value={tokenBudget.unlimited ? "نامحدود" : fmt.int(tokenBudget.limit)} />
          <Stat title="باقی‌مانده پلن" value={tokenBudget.unlimited ? "—" : fmt.int(tokenBudget.plan_remaining)} />
          <Stat title="توکن بسته/دستی" value={fmt.int(tokenBudget.topup_remaining)} />
          {tokenBudget.unavailable_events ? <p className="text-sm text-amber-700 md:col-span-4">{fmt.int(tokenBudget.unavailable_events)} فراخوانی بدون عدد مصرف از سرویس هوش مصنوعی ثبت شده و در مصرف شمرده نشده است.</p> : null}
          <label><span className="label">افزودن توکن</span><input className="input" inputMode="numeric" dir="ltr" required value={tokenGrant.tokens} onChange={(event) => setTokenGrant({ ...tokenGrant, tokens: fmt.latinDigits(event.target.value).replace(/[^0-9]/g, "") })} /></label>
          <label className="md:col-span-2"><span className="label">توضیح</span><input className="input" value={tokenGrant.note} onChange={(event) => setTokenGrant({ ...tokenGrant, note: event.target.value })} /></label>
          <div className="flex items-end"><button className="btn" disabled={!tokenGrant.tokens}>اعمال توکن</button></div>
        </form>
      ) : null}

      <div className="grid gap-4">
        <form className="card grid gap-3" onSubmit={submitTopup}>
          <h2 className="font-bold">شارژ دستی</h2>
          <div>
            <label className="label">دقیقه</label>
            <input
              className="input"
              type="text"
              inputMode="numeric"
              value={fmt.digits(topup.minutes)}
              onChange={(event) =>
                setTopup({ ...topup, minutes: Number(fmt.latinDigits(event.target.value)) })
              }
              required
            />
          </div>
          <div>
            <label className="label">مبلغ تومان (اختیاری)</label>
            <input
              className="input"
              type="text"
              inputMode="numeric"
              value={fmt.digits(topup.toman)}
              onChange={(event) =>
                setTopup({ ...topup, toman: fmt.latinDigits(event.target.value) })
              }
            />
          </div>
          <div>
            <label className="label">توضیح</label>
            <input
              className="input"
              value={topup.note}
              onChange={(event) => setTopup({ ...topup, note: event.target.value })}
            />
          </div>
          <button className="btn">اعمال شارژ</button>
        </form>


      </div>

      </div></div>
      <div hidden={tab !== "settings"}><div className="space-y-4">
        <div className="card space-y-3">
          <h2 className="font-bold">تنظیمات سازمان</h2>
          <div>
            <label className="label">حداکثر کار همزمان</label>
            <input
              className="input"
              type="text"
              inputMode="numeric"
              value={fmt.digits(settingsDraft.max_concurrent_jobs)}
              onChange={(event) => setSettingsDraft({...settingsDraft, max_concurrent_jobs: Number(fmt.latinDigits(event.target.value))})}
            />
          </div>
          <div>
            <label className="label">نگهداشت صوت (روز)</label>
            <input
              className="input"
              type="text"
              inputMode="numeric"
              value={fmt.digits(settingsDraft.audio_retention_days)}
              onChange={(event) => setSettingsDraft({...settingsDraft, audio_retention_days: Number(fmt.latinDigits(event.target.value))})}
            />
          </div>
          <div>
            <label className="label" htmlFor="tenant-call-asr-mode">حالت تبدیل صدای تماس</label>
            <select id="tenant-call-asr-mode" className="input rounded-none" value={settingsDraft.call_asr_mode}
              onChange={(event) => setSettingsDraft({ ...settingsDraft, call_asr_mode: event.target.value as TenantDetail["call_asr_mode"] })}>
              <option value="inherit">تنظیم پیش‌فرض سامانه</option>
              <option value="legacy">مسیر استاندارد</option>
              <option value="vad_segment">قطعه‌بندی گفتار جلسه‌نگار</option>
            </select>
          </div>
          <div>
            <label className="label" htmlFor="tenant-call-asr-profile">پروفایل تشخیص گفتار</label>
            <select id="tenant-call-asr-profile" className="input rounded-none" value={settingsDraft.call_asr_profile}
              onChange={(event) => setSettingsDraft({ ...settingsDraft, call_asr_profile: event.target.value as TenantDetail["call_asr_profile"] })}>
              <option value="inherit">تنظیم پیش‌فرض سامانه</option>
              <option value="jalase_negar">جلسه‌نگار</option>
              <option value="telephony">تلفنی</option>
            </select>
          </div>
          <button className="btn" type="button" disabled={savingSettings}
            onClick={() => void patchTenant(settingsDraft)}>ذخیره تنظیمات</button>
        </div>      {tenantId ? <div className="card">
        <h2 className="mb-2 font-bold">دستورهای سفارشی هوش مصنوعی</h2>
        <TenantAiInstructions tenantId={tenantId} />
      </div> : null}

      </div></div>
<div hidden={tab !== "users"}><div className="space-y-4">
      <div className="card">
        <h2 className="mb-2 font-bold">کاربران</h2>
        {!userPage || userPage.items.length === 0 ? (
          <Empty>کاربری برای این سازمان ثبت نشده است.</Empty>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>ایمیل</th>
                <th>نقش</th>
                <th>موبایل</th>
                <th>داخلی</th>
                <th>ایجاد</th>
              </tr>
            </thead>
            <tbody>
              {userPage.items.map((user) => (
                <tr key={user.id}>
                  <td dir="ltr">{user.email}</td>
                  <td>
                    {user.role === "org_admin"
                      ? "مدیر سازمان"
                      : user.role === "operator"
                        ? "اپراتور"
                        : user.role === "viewer"
                          ? "بیننده"
                          : user.role}
                  </td>
                  <td dir="ltr">{user.mobile_number ? fmt.digits(user.mobile_number) : "—"}</td>
                  <td dir="ltr">{user.extension ? fmt.digits(user.extension) : "—"}</td>
                  <td>{fmt.date(user.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {userPage ? <Pagination offset={userOffset} limit={limit} total={userPage.total} onChange={setUserOffset} /> : null}
        <p className="mt-3 text-xs text-slate-400">
          اپراتور {fmt.int(tenant.users.filter((user) => user.role === "operator").length)} از{" "}
          {fmt.int(tenant.max_operators)} مجاز
        </p>
      </div>
</div></div>
      <div hidden={tab !== "billing"}><div className="space-y-4">
      {commerce ? <div className="grid gap-4 md:grid-cols-2">
        <section className="card md:col-span-2 overflow-x-auto"><h2 className="mb-3 font-bold">اشتراک و مصرف</h2><p className="mb-2 text-sm">پیام‌های موفق دستیار: {fmt.int(commerce.assistant_messages_total)}</p>
          {commerce.subscriptions.length === 0 ? <Empty>اشتراکی برای این سازمان ثبت نشده است.</Empty> : <DataTable tableId="tenantdetail_1" className="table"><thead><tr><th>وضعیت</th><th>دوره</th><th>شروع</th><th>پایان</th><th>ظرفیت</th><th>نرخ دقیقه</th><th>پیام دستیار</th></tr></thead><tbody>{commerce.subscriptions.map((row) => <tr key={String(row.id)}><td>{label(row.status)}{row.cancel_at_period_end ? <small className="block text-amber-600">لغو در پایان دوره</small> : null}</td><td>{label(row.billing_period)}</td><td>{fmt.date(String(row.period_start))}</td><td>{fmt.date(String(row.period_end))}</td><td>{fmt.int(Number(row.base_operators) + Number(row.extra_operators))}</td><td>{fmt.toman(Number(row.price_per_minute_toman))}</td><td>{fmt.int(Number(row.assistant_monthly_messages))}</td></tr>)}</tbody></DataTable>}
        </section>
        <section className="card overflow-x-auto"><h2 className="mb-3 font-bold">اعتبارها</h2>
          {commerce.credit_grants.length === 0 ? <Empty>اعتباری برای این سازمان ثبت نشده است.</Empty> : <DataTable tableId="tenantdetail_2" className="table"><thead><tr><th>منبع</th><th>کل</th><th>باقی‌مانده</th><th>انقضا</th></tr></thead><tbody>{commerce.credit_grants.map((row) => <tr key={String(row.id)}><td>{label(row.source)}</td><td>{fmt.minutes(Number(row.total_seconds))}</td><td>{fmt.minutes(Number(row.remaining_seconds))}</td><td>{row.expires_at ? fmt.date(String(row.expires_at)) : "—"}</td></tr>)}</tbody></DataTable>}
        </section>
        <section className="card overflow-x-auto"><h2 className="mb-3 font-bold">رزروهای باز</h2>
          {commerce.reservations.length === 0 ? <Empty>رزرو بازی وجود ندارد.</Empty> : <DataTable tableId="tenantdetail_3" className="table"><thead><tr><th>وضعیت</th><th>مدت</th><th>زمان</th></tr></thead><tbody>{commerce.reservations.map((row) => <tr key={String(row.id)}><td>{label(row.status)}</td><td>{fmt.minutes(Number(row.seconds))}</td><td>{fmt.dateTime(String(row.created_at))}</td></tr>)}</tbody></DataTable>}
        </section>
        <section className="card md:col-span-2 overflow-x-auto"><h2 className="mb-3 font-bold">سفارش‌های سازمان</h2>
          {commerce.orders.length === 0 ? <Empty>سفارشی برای این سازمان ثبت نشده است.</Empty> : <DataTable tableId="tenantdetail_4" className="table"><thead><tr><th>شماره</th><th>نوع</th><th>وضعیت</th><th>مبلغ</th><th>ایجاد</th><th>پرداخت</th></tr></thead><tbody>{commerce.orders.map((row) => <tr key={String(row.id)}><td dir="ltr">{String(row.number)}</td><td>{label(row.kind)}</td><td>{label(row.status)}</td><td>{fmt.toman(Number(row.amount_toman))}</td><td>{fmt.dateTime(String(row.created_at))}</td><td>{row.paid_at ? fmt.dateTime(String(row.paid_at)) : "—"}</td></tr>)}</tbody></DataTable>}
        </section>
      </div> : null}

      <div className="card">
        <h2 className="mb-2 font-bold">تراکنش‌های اعتبار</h2>
        {ledger.length === 0 ? (
          <Empty>تراکنشی برای این سازمان ثبت نشده است.</Empty>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>زمان</th>
                <th>نوع</th>
                <th>ثانیه</th>
                <th>تومان</th>
              </tr>
            </thead>
            <tbody>
              {ledger.map((entry) => (
                <tr key={entry.id}>
                  <td>{fmt.dateTime(entry.created_at)}</td>
                  <td>{entry.kind === "api_request" ? "درخواست API" : label(entry.kind)}</td>
                  <td dir="ltr">{fmt.int(entry.seconds_delta)}</td>
                  <td dir="ltr">{fmt.int(entry.toman_delta)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <Pagination offset={ledgerOffset} limit={limit} total={ledgerTotal} onChange={setLedgerOffset} />
      </div>
      </div></div>
    </div>
  );
}
