import { useToast } from "@cbi/web-shared/components/Toast";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import JalaliDatePicker from "@cbi/web-shared/components/JalaliDatePicker";
import { fmt, request } from "../api";
import OrderPaymentPanel from "../components/OrderPaymentPanel";
import { ErrorBox, Pagination } from "../components/Widgets";
import { PageHeader } from "../components/PageHeader";
import { isOrgAdmin, useAuth } from "../auth";
import { hasPanelAccess } from "../lib/panelAccess";
import { useTablePageSize, useTableOffset } from "../lib/useTablePagination";
import type { Page } from "../types";

const INSTALL_KINDS = [
  { value: "initial", label: "نصب اولیه — رایگان" },
  { value: "reinstall", label: "نصب مجدد — ۳ میلیون تومان" },
  { value: "dedicated", label: "نصب اختصاصی — ۲۰ میلیون تومان" },
] as const;

const PBX_TYPES = [
  { value: "FreePBX", label: "FreePBX" },
  { value: "Issabel", label: "ایزابل (Issabel)" },
  { value: "Asterisk", label: "Asterisk خام" },
  { value: "other", label: "سایر" },
] as const;

const CONNECTION_METHODS = [
  { value: "API Agent", label: "API Agent (Python)" },
  { value: "FreePBX Module", label: "ماژول FreePBX" },
  { value: "Issabel Module", label: "ماژول ایزابل" },
  { value: "other", label: "سایر روش‌ها" },
] as const;

const INSTALL_KIND_LABELS: Record<string, string> = { initial: "نصب اولیه رایگان", reinstall: "نصب مجدد عادی", dedicated: "نصب اختصاصی" };
const INSTALL_STATUS_LABELS: Record<string, string> = { requested: "ثبت‌شده", paid: "پرداخت‌شده", reviewing: "در حال بررسی", scheduled: "زمان‌بندی‌شده", in_progress: "در حال انجام", completed: "انجام‌شده", canceled: "لغوشده" };

type InstallationRow = {
  id: string;
  kind: string;
  status: string;
  pbx_type: string;
  extension_count: number;
  created_at: string;
  order_id: string | null;
};

export default function Install({ embedded = false }: { embedded?: boolean }) {
  const notify = useToast();
  const { session } = useAuth();
  const orgAdmin = isOrgAdmin(session?.role);
  const canManageKeys = hasPanelAccess(session, "integrations");
  const [limit] = useTablePageSize();
  const [installationOffset, setInstallationOffset] = useTableOffset("installation_offset");
  const [installationTotal, setInstallationTotal] = useState(0);
  const [key, setKey] = useState("");
  const [result, setResult] = useState<{ tenant: string | null; balance_minutes: number; archive_format: string; archive_password_configured: boolean } | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [testError, setTestError] = useState<string | null>(null);
  const [payingOrder, setPayingOrder] = useState<{ id: string; amount: number } | null>(null);
  const [installations, setInstallations] = useState<InstallationRow[]>([]);
  const [installForm, setInstallForm] = useState({ kind: "initial", pbx_type: "FreePBX", pbx_version: "", extension_count: 1, connection_method: "API Agent", technical_contact: "", preferred_time: "", notes: "" });

  async function reloadInstallations() {
    const page = await request<Page<InstallationRow>>(`/v1/installation-requests?limit=${limit}&offset=${installationOffset}`);
    setInstallations(page.items);
    setInstallationTotal(page.total);
  }

  useEffect(() => {
    if (!orgAdmin) return;
    reloadInstallations().catch((reason) => setFormError((reason as Error).message));
  }, [orgAdmin, limit, installationOffset]);

  async function createInstallation(event: React.FormEvent) {
    event.preventDefault();
    setFormError(null);
    try {
      const created = await request<{ order_id: string | null; amount_toman?: number }>("/v1/installation-requests", { method: "POST", headers: { "Idempotency-Key": crypto.randomUUID() }, body: installForm });
      notify("درخواست نصب ثبت شد.");
      if (created.order_id) {
        setPayingOrder({ id: created.order_id, amount: created.amount_toman ?? 0 });
      }
      await reloadInstallations();
    } catch (reason) { setFormError((reason as Error).message); }
  }

  async function test(event: React.FormEvent) {
    event.preventDefault();
    setResult(null);
    setTestError(null);
    try {
      const response = await fetch("/v1/ingest/health", {
        headers: { Authorization: `Bearer ${key}` },
      });
      if (!response.ok) {
        const body = await response.json().catch(() => null);
        setTestError(body?.error?.message ?? `خطای ${response.status}`);
        return;
      }
      setResult(await response.json());
      notify("اتصال تأیید شد. جزئیات را در همین بخش ببینید.");
    } catch (err) {
      setTestError((err as Error).message);
    }
  }

  return (
    <div className="space-y-4">
      {embedded ? null : <PageHeader title="راه‌اندازی" description="درخواست نصب، راهنمای اتصال سرور تلفنی و آزمون اتصال عامل" />}
      {payingOrder ? <OrderPaymentPanel orderId={payingOrder.id} amountToman={payingOrder.amount} title="پرداخت هزینه نصب" onClose={() => setPayingOrder(null)} onError={setFormError} /> : null}

      <div className={`grid gap-4 ${orgAdmin ? "lg:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)]" : ""}`}>
        {orgAdmin ? (
          <section className="card">
            <h2 className="font-bold">درخواست نصب و استقرار</h2>
            <p className="section-hint">نصب اولیه یک‌بار رایگان است؛ نصب مجدد و نصب اختصاصی پس از ثبت درخواست به‌صورت سفارش قابل پرداخت نمایش داده می‌شود.</p>
            <form className="mt-4 grid gap-3 sm:grid-cols-2" onSubmit={createInstallation}>
              <label>
                <span className="label">نوع درخواست</span>
                <select className="input" value={installForm.kind} onChange={(event) => setInstallForm({ ...installForm, kind: event.target.value })}>
                  {INSTALL_KINDS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
                </select>
              </label>
              <label>
                <span className="label">نوع مرکز تلفن</span>
                <select className="input" value={installForm.pbx_type} onChange={(event) => setInstallForm({ ...installForm, pbx_type: event.target.value })}>
                  {PBX_TYPES.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
                </select>
              </label>
              <label>
                <span className="label">نسخهٔ مرکز تلفن</span>
                <input className="input" dir="ltr" placeholder="17" value={installForm.pbx_version} onChange={(event) => setInstallForm({ ...installForm, pbx_version: event.target.value })} />
              </label>
              <label>
                <span className="label">تعداد داخلی</span>
                <input className="input" dir="ltr" type="number" min={1} required value={installForm.extension_count} onChange={(event) => setInstallForm({ ...installForm, extension_count: Number(event.target.value) })} />
              </label>
              <label>
                <span className="label">روش اتصال</span>
                <select className="input" value={installForm.connection_method} onChange={(event) => setInstallForm({ ...installForm, connection_method: event.target.value })}>
                  {CONNECTION_METHODS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
                </select>
              </label>
              <label>
                <span className="label">نام و تماس مسئول فنی</span>
                <input className="input" required placeholder="نام و شمارهٔ تماس" value={installForm.technical_contact} onChange={(event) => setInstallForm({ ...installForm, technical_contact: event.target.value })} />
              </label>
              <div>
                <span className="label">زمان ترجیحی نصب</span>
                <JalaliDatePicker includeTime value={installForm.preferred_time} onChange={(value) => setInstallForm({ ...installForm, preferred_time: value })} placeholder="انتخاب زمان" />
              </div>
              <label className="sm:col-span-2">
                <span className="label">توضیحات غیرمحرمانه</span>
                <textarea className="input" rows={2} maxLength={3000} placeholder="هر نکته‌ای که به نصب کمک می‌کند؛ رمز یا کلید در این فیلد ننویسید." value={installForm.notes} onChange={(event) => setInstallForm({ ...installForm, notes: event.target.value })} />
              </label>
              <div className="form-actions sm:col-span-2"><button className="btn" type="submit">ثبت درخواست</button></div>
            </form>
            <ErrorBox message={formError} />
            {installations.length ? (
              <div className="mt-5 overflow-x-auto">
                <table className="table min-w-[560px]">
                  <thead><tr><th>نوع</th><th>مرکز تلفن</th><th>داخلی</th><th>وضعیت</th><th>تاریخ ثبت</th></tr></thead>
                  <tbody>
                    {installations.map((item) => (
                      <tr key={item.id}>
                        <td>{INSTALL_KIND_LABELS[item.kind] ?? item.kind}</td>
                        <td>{item.pbx_type}</td>
                        <td className="tabular-nums">{fmt.int(item.extension_count)}</td>
                        <td>{INSTALL_STATUS_LABELS[item.status] ?? item.status}</td>
                        <td>{fmt.dateTime(item.created_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <Pagination page={Math.floor(installationOffset / limit) + 1} hasPrevious={installationOffset > 0} hasNext={installationOffset + limit < installationTotal} total={installationTotal} onPrevious={() => setInstallationOffset(Math.max(0, installationOffset - limit))} onNext={() => setInstallationOffset(installationOffset + limit)} />
              </div>
            ) : null}
          </section>
        ) : null}

        <div className="space-y-4">
          <section className="card">
            <h2 className="font-bold">شروع سریع</h2>
            <p className="section-hint">سه گام تا ثبت اولین تماس ضبط‌شده.</p>
            <ol className="setup-steps mt-3">
              <li className="setup-step">
                <span className="setup-step-index" aria-hidden="true">۱</span>
                <div>
                  <div className="setup-step-title">کلید ارسال بسازید</div>
                  <p className="setup-step-body">فرمت ارسال را GZIP یا ZIP انتخاب کنید و فایل پیکربندی را دانلود کنید.
                    {canManageKeys ? <> <Link to="/account-settings?tab=integrations">رفتن به اتصال‌ها</Link></> : null}
                  </p>
                </div>
              </li>
              <li className="setup-step">
                <span className="setup-step-index" aria-hidden="true">۲</span>
                <div>
                  <div className="setup-step-title">عامل یا ماژول را نصب کنید</div>
                  <p className="setup-step-body">روی FreePBX ماژول Seda Sanj را نصب کنید یا Python Agent را با فایل TOML در مسیر <code dir="ltr">/etc/cbi-agent</code> راه بیندازید.</p>
                </div>
              </li>
              <li className="setup-step">
                <span className="setup-step-index" aria-hidden="true">۳</span>
                <div>
                  <div className="setup-step-title">اتصال را بیازمایید</div>
                  <p className="setup-step-body">کلید را در آزمون اتصال وارد کنید؛ سپس یک تماس آزمایشی ورودی و خروجی بگیرید.</p>
                </div>
              </li>
            </ol>
          </section>

          <section className="card">
            <h2 className="font-bold">آزمون اتصال عامل</h2>
            <p className="section-hint">اعتبار، فرمت آرشیو و وضعیت رمز ZIP را با همین کلید بررسی کنید.</p>
            <form className="mt-3 flex flex-col gap-2" onSubmit={test}>
              <input
                className="input"
                aria-label="کلید API"
                dir="ltr"
                placeholder="sk_live_..."
                value={key}
                onChange={(event) => setKey(event.target.value)}
                required
              />
              <button className="btn" type="submit">آزمون اتصال</button>
            </form>
            <ErrorBox message={testError} />
            {result ? (
              <div className="mt-3 grid gap-2 border border-[var(--color-success)] bg-[var(--color-selected)] p-3 text-sm">
                <div><span className="setup-result-label">سازمان</span>{result.tenant ?? "—"}</div>
                <div><span className="setup-result-label">اعتبار</span>{fmt.int(result.balance_minutes)} دقیقه</div>
                <div><span className="setup-result-label">فرمت</span><span dir="ltr">{result.archive_format?.toUpperCase()}</span></div>
                <div><span className="setup-result-label">رمز ZIP</span>{result.archive_password_configured ? "فعال" : "غیرفعال"}</div>
              </div>
            ) : null}
          </section>
        </div>
      </div>

      <section className="card">
        <h2 className="font-bold">راهنمای تکمیلی</h2>
        <p className="section-hint">جزئیات نصب ماژول و رفتار عامل در خطا؛ فقط هنگام نیاز باز کنید.</p>
        <details className="setup-details mt-3">
          <summary>مراحل کامل راه‌اندازی روی مرکز تلفن</summary>
          <ol className="mt-3 list-decimal space-y-2 ps-6 text-sm leading-7">
            <li>ffmpeg و پایتون ۳٫۱۲ را روی سرور تلفنی نصب کنید.</li>
            <li>یک API key با فرمت GZIP یا ZIP بسازید و خروجی مخصوص روش اتصال خود را دانلود کنید.</li>
            <li>برای FreePBX، ماژول Seda Sanj را نصب و JSON را در تب Import Configuration بارگذاری و تأیید کنید.</li>
            <li>برای ثبت تماس‌های بی‌پاسخ FreePBX، تب Missed Calls ماژول را بررسی کنید؛ CDR backend باید فعال باشد و راهنمای فقط‌خواندنی ماژول تنظیمات <code dir="ltr">unanswered=yes</code> و <code dir="ltr">congestion=yes</code> در بخش <code dir="ltr">[general]</code> فایل <code dir="ltr">cdr.conf</code> را بررسی می‌کند. ماژول تنظیمات سراسری Asterisk را تغییر نمی‌دهد.</li>
            <li>برای Python Agent، TOML را در <code dir="ltr">/etc/cbi-agent</code> قرار دهید و AMI را فقط‌خواندنی تنظیم کنید.</li>
            <li>در FreePBX ضبط دوکاناله توسط ماژول مدیریت می‌شود؛ dialplan دستی فقط برای Python Agent لازم است.</li>
            <li>پس از نصب، اعتبارسنجی تنظیمات و یک تماس آزمایشی ورودی و خروجی انجام دهید.</li>
          </ol>
        </details>
        <details className="setup-details">
          <summary>رفتار عامل در خطا و بازیابی</summary>
          <div className="mt-3 overflow-x-auto">
            <table className="table min-w-[560px]">
              <thead><tr><th>وضعیت</th><th>نمونه</th><th>رفتار agent</th></tr></thead>
              <tbody>
                <tr><td>کمبود اعتبار</td><td dir="ltr">402</td><td>blocked_credit؛ بدون مصرف attempt و ادامه خودکار پس از شارژ</td></tr>
                <tr><td>موقت</td><td dir="ltr">429, 5xx, timeout</td><td>نگه‌داری در spool و retry با backoff</td></tr>
                <tr><td>دائمی</td><td dir="ltr">401, 403, 413, 415, 422</td><td>انتقال metadata به dead-letter و نگه‌داری فایل برای بررسی</td></tr>
                <tr><td>موفق یا تکراری</td><td dir="ltr">200, 201</td><td>پاک‌سازی یا انتقال به uploaded طبق تنظیمات</td></tr>
              </tbody>
            </table>
          </div>
        </details>
      </section>
    </div>
  );
}
