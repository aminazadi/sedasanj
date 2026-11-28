import { useCallback, useEffect, useState } from "react";
import { ApiError, request } from "../api";
import { ErrorBox, Loading } from "../components/Widgets";

const BASE = "/v1/admin/jalase/customers";

type Customer = {
  user_id: string;
  tenant_id: string;
  name: string;
  mobile: string;
  created_at: string;
  tenant_status: string;
};

type Listing = { items: Customer[]; total: number };

type Grant = { id: string; source: string; total_tokens: number; remaining_tokens: number; expires_at: string | null; created_at: string };
type Order = { id: string; number: string; kind: string; status: string; amount_toman: number; created_at: string; paid_at: string | null; invoice_id: string | null };
type Payment = { id: string; order_id: string; gateway: string; status: string; amount_rial: number; ref_id: string | null; failure_code: string | null; created_at: string };

type Detail = {
  tenant: { id: string; name: string; status: string; created_at: string };
  owner: { id: string; name: string; mobile: string; email: string | null; created_at: string } | null;
  subscription: {
    status: string;
    plan_code: string;
    plan_name: string;
    billing_period: string;
    period_start: string;
    period_end: string;
    cancel_at_period_end: boolean;
    monthly_tokens: number | null;
    monthly_price_toman: number;
  } | null;
  usage: {
    unlimited?: boolean;
    plan_hours?: number;
    used_hours?: number;
    plan_remaining_hours?: number;
    bonus_hours?: number;
    remaining_hours?: number;
    exhausted?: boolean;
    resets_at?: string | null;
  };
  grants: Grant[];
  orders: Order[];
  payments: Payment[];
  history: { days: number; total_tokens: number; total_hours: number };
};

const number = new Intl.NumberFormat("fa-IR");
const date = (value: string | null | undefined) => (value ? new Date(value).toLocaleDateString("fa-IR") : "—");

const SOURCES: Record<string, string> = {
  purchase: "خرید",
  reward: "نشان",
  invite: "دعوت",
  admin: "دستی",
  gift: "هدیه",
  refund: "بازپرداخت",
};

const STATUSES: Record<string, string> = {
  active: "فعال",
  trialing: "آزمایشی",
  grace: "مهلت تمدید",
  expired: "منقضی",
  canceled: "لغوشده",
  pending_payment: "در انتظار پرداخت",
};

const ORDER_STATUSES: Record<string, string> = {
  draft: "پیش‌نویس",
  pending_payment: "در انتظار پرداخت",
  paid: "پرداخت‌شده",
  canceled: "لغوشده",
  partially_refunded: "بازپرداخت جزئی",
  refunded: "بازپرداخت‌شده",
};

const message = (reason: unknown) =>
  reason instanceof ApiError ? reason.message : "ارتباط با سامانه برقرار نشد. اتصال را بررسی و دوباره تلاش کنید.";

export default function JalaseCustomers() {
  const [query, setQuery] = useState("");
  const [applied, setApplied] = useState("");
  const [data, setData] = useState<Listing | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<Customer | null>(null);
  const [detail, setDetail] = useState<Detail | null>(null);
  const [detailError, setDetailError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const params = new URLSearchParams({ limit: "50", offset: "0" });
      if (applied.trim()) params.set("q", applied.trim());
      setData(await request<Listing>(`${BASE}?${params}`));
      setError(null);
    } catch (reason) {
      setError(message(reason));
    }
  }, [applied]);

  useEffect(() => { void load(); }, [load]);

  useEffect(() => {
    if (!selected) return;
    let live = true;
    setDetail(null);
    setDetailError(null);
    request<Detail>(`${BASE}/${selected.tenant_id}`)
      .then((value) => { if (live) setDetail(value); })
      .catch((reason) => { if (live) setDetailError(message(reason)); });
    return () => { live = false; };
  }, [selected]);

  return <div className="space-y-4">
    <div>
      <h1 className="text-2xl font-bold">مشتریان جلسه‌نگار</h1>
      <p className="mt-1 text-sm text-slate-500">هر حساب شخصی با پلن، مصرف، اعتبار اضافه، سفارش‌ها و پرداخت‌هایش. برای بررسی «پول گرفته شد ولی ساعت اضافه نشد» از همین‌جا شروع کنید.</p>
    </div>
    <form className="card flex flex-wrap items-end gap-3" onSubmit={(event) => { event.preventDefault(); setApplied(query); }}>
      <label className="flex-1"><span className="label">نام یا موبایل</span><input className="input" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="۰۹۱۲…" /></label>
      <button className="btn">جست‌وجو</button>
      {applied ? <button type="button" className="btn-ghost" onClick={() => { setQuery(""); setApplied(""); }}>پاک‌کردن</button> : null}
    </form>
    <ErrorBox message={error} />
    {!data ? <Loading /> : <>
      <p className="text-sm text-slate-500">{number.format(data.total)} حساب</p>
      <div className="card overflow-x-auto">
        <table className="table"><thead><tr><th>نام</th><th>موبایل</th><th>وضعیت حساب</th><th>عضویت</th><th /></tr></thead>
          <tbody>{data.items.map((item) => <tr key={item.tenant_id}>
            <td>{item.name}</td>
            <td dir="ltr">{item.mobile}</td>
            <td>{item.tenant_status === "active" ? "فعال" : item.tenant_status === "suspended" ? "معلق" : item.tenant_status}</td>
            <td>{date(item.created_at)}</td>
            <td><button className="btn-ghost text-xs" onClick={() => setSelected(item)}>پروندهٔ حساب</button></td>
          </tr>)}</tbody></table>
        {data.items.length === 0 ? <p className="p-4 text-sm text-slate-500">حسابی با این مشخصات پیدا نشد.</p> : null}
      </div>
    </>}
    {selected ? <div className="fixed inset-0 z-40 flex justify-start bg-black/30" onClick={() => setSelected(null)}>
      <div className="h-full w-full max-w-2xl overflow-y-auto bg-white p-5 shadow-xl" onClick={(event) => event.stopPropagation()}>
        <div className="mb-4 flex items-start justify-between gap-3">
          <div>
            <h2 className="text-xl font-bold">{selected.name}</h2>
            <p className="text-sm text-slate-500" dir="ltr">{selected.mobile}</p>
          </div>
          <button className="btn-ghost" onClick={() => setSelected(null)}>بستن</button>
        </div>
        <ErrorBox message={detailError} />
        {!detail ? <Loading /> : <div className="space-y-4">
          <section className="card">
            <h3 className="mb-2 font-semibold">اشتراک</h3>
            {detail.subscription ? <div className="grid grid-cols-2 gap-2 text-sm">
              <span>پلن</span><span>{detail.subscription.plan_name}</span>
              <span>وضعیت</span><span>{STATUSES[detail.subscription.status] ?? detail.subscription.status}</span>
              <span>پایان دوره</span><span>{date(detail.subscription.period_end)}</span>
              <span>قیمت ماهانه</span><span>{number.format(detail.subscription.monthly_price_toman)} تومان</span>
              <span>لغو در پایان دوره</span><span>{detail.subscription.cancel_at_period_end ? "بله" : "خیر"}</span>
            </div> : <p className="text-sm text-slate-500">اشتراکی ثبت نشده است.</p>}
          </section>
          <section className="card">
            <h3 className="mb-2 font-semibold">مصرف</h3>
            <div className="grid grid-cols-2 gap-2 text-sm">
              <span>ساعت پلن</span><span>{number.format(detail.usage.plan_hours ?? 0)}</span>
              <span>مصرف‌شده</span><span>{number.format(detail.usage.used_hours ?? 0)}</span>
              <span>باقی‌ماندهٔ پلن</span><span>{number.format(detail.usage.plan_remaining_hours ?? 0)}</span>
              <span>اعتبار اضافه</span><span>{number.format(detail.usage.bonus_hours ?? 0)}</span>
              <span>مصرف ۳۰ روز</span><span>{number.format(detail.history.total_hours)} ساعت / {number.format(detail.history.total_tokens)} توکن</span>
            </div>
          </section>
          <section className="card overflow-x-auto">
            <h3 className="mb-2 font-semibold">اعتبارهای اضافه</h3>
            <table className="table"><thead><tr><th>منبع</th><th>کل</th><th>باقی</th><th>ثبت</th><th>انقضا</th></tr></thead>
              <tbody>{detail.grants.map((grant) => <tr key={grant.id}>
                <td>{SOURCES[grant.source] ?? grant.source}</td>
                <td>{number.format(grant.total_tokens)}</td>
                <td>{number.format(grant.remaining_tokens)}</td>
                <td>{date(grant.created_at)}</td>
                <td>{date(grant.expires_at)}</td>
              </tr>)}</tbody></table>
            {detail.grants.length === 0 ? <p className="text-sm text-slate-500">اعتبار اضافه‌ای ندارد.</p> : null}
          </section>
          <section className="card overflow-x-auto">
            <h3 className="mb-2 font-semibold">سفارش‌ها</h3>
            <table className="table"><thead><tr><th>شماره</th><th>نوع</th><th>وضعیت</th><th>مبلغ</th><th>تاریخ</th><th /></tr></thead>
              <tbody>{detail.orders.map((order) => <tr key={order.id}>
                <td dir="ltr">{order.number}</td>
                <td>{order.kind === "subscription" ? "پلن" : order.kind === "token_pack" ? "ساعت اضافه" : order.kind}</td>
                <td>{ORDER_STATUSES[order.status] ?? order.status}</td>
                <td>{number.format(order.amount_toman)} تومان</td>
                <td>{date(order.paid_at ?? order.created_at)}</td>
                <td>{order.invoice_id ? <a className="text-emerald-700 underline" href={`/commerce?order=${order.id}`}>فاکتور</a> : "—"}</td>
              </tr>)}</tbody></table>
          </section>
          <section className="card overflow-x-auto">
            <h3 className="mb-2 font-semibold">پرداخت‌ها</h3>
            <table className="table"><thead><tr><th>درگاه</th><th>وضعیت</th><th>مبلغ (ریال)</th><th>مرجع</th><th>تاریخ</th></tr></thead>
              <tbody>{detail.payments.map((payment) => <tr key={payment.id}>
                <td dir="ltr">{payment.gateway}</td>
                <td>{payment.status}</td>
                <td>{number.format(payment.amount_rial)}</td>
                <td dir="ltr">{payment.ref_id ?? payment.failure_code ?? "—"}</td>
                <td>{date(payment.created_at)}</td>
              </tr>)}</tbody></table>
            {detail.payments.length === 0 ? <p className="text-sm text-slate-500">پرداختی ندارد.</p> : null}
          </section>
        </div>}
      </div>
    </div> : null}
  </div>;
}
