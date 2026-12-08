import { useState } from "react";
import { useResource } from "@cbi/web-shared/lib/useResource";
import { fmt, request } from "../api";
import { startPayment, type GatewayCode, type PaymentMethod } from "../lib/payment";
import { ErrorBox } from "./Widgets";

type Plan = { id: string; name: string; capacity_gib: number; price_toman: number; term_days: number; retention_days: number | null };
type Order = { id: string; amount_toman: number };

export default function StoragePlanCheckout({ headingLevel: Heading = "h3" }: { headingLevel?: "h2" | "h3" }) {
  const offers = useResource((signal) => request<Plan[]>("/v1/billing/storage/plans", { signal }), []);
  const [order, setOrder] = useState<Order | null>(null);
  const [target, setTarget] = useState<{ version: string; key: string } | null>(null);
  const [gateway, setGateway] = useState<GatewayCode | "">("");
  const methods = useResource((signal) => order
    ? request<PaymentMethod[]>(`/v1/billing/payment-methods?amount_toman=${order.amount_toman}`, { signal })
    : Promise.resolve([]), [order?.id]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function create(version: string) {
    const key = target?.version === version ? target.key : crypto.randomUUID();
    setTarget({ version, key }); setError(null); setBusy(true); setOrder(null); setGateway("");
    try {
      setOrder(await request<Order>("/v1/billing/storage/orders", {
        method: "POST", body: { version_id: version }, headers: { "Idempotency-Key": key },
      }));
    } catch (failure) { setError((failure as Error).message); }
    finally { setBusy(false); }
  }

  async function pay() {
    if (!order || !gateway || busy) return;
    setBusy(true); setError(null);
    try { await startPayment(order.id, gateway); }
    catch (failure) { setError((failure as Error).message); setBusy(false); }
  }

  return <section className="space-y-3" aria-label="خرید فضای ذخیره‌سازی">
    <Heading className="font-bold">خرید فضای ذخیره‌سازی</Heading>
    <ErrorBox message={error || offers.error || methods.error} />
    {offers.loading && <p role="status">در حال دریافت پلن‌ها</p>}
    {offers.status === "error" && <button className="btn-ghost" type="button" onClick={() => offers.reload()}>دریافت دوبارهٔ پلن‌ها</button>}
    {offers.status === "ready" && offers.data?.length === 0 && <p>در حال حاضر پلنی برای این حساب عرضه نشده است.</p>}
    {offers.data?.map((plan) => <div key={plan.id} className="flex flex-wrap items-center justify-between gap-2">
      <div><b>{plan.name}</b> · {fmt.int(plan.capacity_gib)} گیگابایت · {fmt.int(plan.term_days)} روز · {fmt.int(plan.price_toman)} تومان</div>
      <button className="btn-ghost" type="button" disabled={busy} onClick={() => void create(plan.id)}>ساخت سفارش</button>
    </div>)}
    {order && <div className="space-y-2 border-t pt-3">
      <p>مبلغ نهایی سفارش {fmt.int(order.amount_toman)} تومان</p>
      {methods.status === "ready" && methods.data?.every((method) => !method.available) && <p>درگاه فعالی برای این مبلغ در دسترس نیست.</p>}
      <label className="block"><span className="label">روش پرداخت</span><select className="input" value={gateway} disabled={busy || methods.loading} onChange={(e) => setGateway(e.target.value as GatewayCode | "")}>
        <option value="">انتخاب درگاه</option>{methods.data?.filter((method) => method.available).map((method) => <option key={method.code} value={method.code}>{method.name}</option>)}
      </select></label>
      <button type="button" className="btn" disabled={!gateway || busy || methods.loading} onClick={() => void pay()}>پرداخت سفارش</button>
    </div>}
  </section>;
}
