import { PasswordInput } from "@cbi/web-shared/components/PasswordInput";
import { useToast } from "@cbi/web-shared/components/Toast";
import { useTablePageSize, useTableOffset } from "../lib/useTablePagination";
import { Icon } from "@iconify/react";
import arrowLeftIcon from "@iconify-icons/lucide/arrow-left";
import checkIcon from "@iconify-icons/lucide/check";
import clipboardIcon from "@iconify-icons/lucide/copy";
import walletIcon from "@iconify-icons/lucide/wallet";
import webhookIcon from "@iconify-icons/lucide/webhook";
import xIcon from "@iconify-icons/lucide/x";
import lockIcon from "@iconify-icons/lucide/lock";
import ToggleSwitch from "@cbi/web-shared/components/ToggleSwitch";
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { fmt, request } from "../api";
import { ROLE_LABELS, useAuth } from "../auth";
import { ErrorBox, Loading, Pagination } from "../components/Widgets";
import { PageHeader } from "../components/PageHeader";
import ApiKeyManager from "../components/ApiKeyManager";
import WebhookDeliveries from "../components/WebhookDeliveries";
import CreditTopUp from "../components/CreditTopUp";
import { usageShares } from "../lib/creditUsage.mjs";
import OrderPaymentPanel from "../components/OrderPaymentPanel";
import SubscriptionPanel from "../components/SubscriptionPanel";
import StoragePlanCheckout from "../components/StoragePlanCheckout";
import TokenTopUp from "../components/TokenTopUp";
import DocumentTabs from "../components/DocumentTabs";
import EditOrganizationUser from "../components/EditOrganizationUser";
import OperatorExtensionInput from "../components/OperatorExtensionInput";
import PanelAccessEditor from "../components/PanelAccessEditor";
import FormDialog from "../components/FormDialog";
import { EMPTY_STATE_ART } from "../components/pageArt";
import addUserArt from "../assets/add-user.svg";
import type {
  AccountInfo,
  ApiKey,
  Balance,
  Package,
  Page,
  SubscriptionInfo,
  User,
  Webhook,
  WebhookCreated,
  WebhookTestResult,
} from "../types";

const EVENTS = ["call.complete", "call.failed", "balance.low", "sales.insight"];
const EVENT_LABELS: Record<string, string> = {
  "call.complete": "تماس تکمیل‌شده",
  "call.failed": "تماس ناموفق",
  "balance.low": "اعتبار رو به پایان",
  "sales.insight": "بینش فروش",
};

const ORDER_KIND_LABELS: Record<string, string> = {
  subscription: "اشتراک",
  credit: "خرید اعتبار",
  credit_purchase: "خرید اعتبار",
  installation: "نصب و استقرار",
  operator_addon: "اپراتور اضافه",
  subscription_upgrade: "ارتقای اشتراک",
  renewal: "تمدید اشتراک",
  token_pack: "بسته توکن هوش مصنوعی",
  storage_capacity: "خرید فضای ذخیره‌سازی",
};

const ORDER_STATUS_LABELS: Record<string, string> = {
  draft: "پیش‌نویس",
  pending_payment: "در انتظار پرداخت",
  paid: "پرداخت‌شده",
  canceled: "لغوشده",
  partially_refunded: "بازپرداخت جزئی",
  refunded: "بازپرداخت‌شده",
};

const EMPTY_USER = {
  email: "",
  password: "",
  role: "operator",
  mobile_number: "",
  extension: "",
  panel_permissions: null as string[] | null,
};

function offsetParam(params: URLSearchParams, name: string): number {
  const value = Number(params.get(name));
  return Number.isInteger(value) && value > 0 ? value : 0;
}

function withOffset(params: URLSearchParams, name: string, value: number): URLSearchParams {
  const next = new URLSearchParams(params);
  if (value > 0) next.set(name, String(value));
  else next.delete(name);
  return next;
}

export type AccountSection = "billing" | "users" | "integrations";

function ApiCredit() {
  const [data, setData] = useState<{price:number; mode:string; available:number; count:number; spent:number}>();
  const [error, setError] = useState("");
  useEffect(() => {
    request<NonNullable<typeof data>>("/v1/billing/api-pricing").then(setData).catch(e => setError(e.message));
  }, []);
  if (!data) return <ErrorBox message={error} />;
  const paid = data.price > 0;
  return <section className="card integ-shell" aria-labelledby="api-credit-title">
    <header className="integ-head">
      <div className="integ-head-copy">
        <h2 id="api-credit-title" className="integ-title">اعتبار درخواست‌های API</h2>
        <p className="integ-subtitle">مصرف و هزینهٔ درخواست‌های اتصال و CRM</p>
      </div>
      <div className="integ-head-actions">
        <span className={`integ-status ${paid ? "is-idle" : "is-online"}`}>{paid ? "کسر از اعتبار" : data.mode === "paid" ? "پرداخت‌شده" : "رایگان"}</span>
      </div>
    </header>
    <div className="integ-body">
      <dl className="integ-metrics">
        <div className="integ-metric"><dt>درخواست‌ها (۳۰ روز گذشته)</dt><dd>{fmt.int(data.count)}</dd></div>
        <div className="integ-metric"><dt>هزینه (۳۰ روز گذشته)</dt><dd>{fmt.toman(data.spent)}</dd></div>
        {paid ? <>
          <div className="integ-metric"><dt>اعتبار قابل استفاده</dt><dd>{fmt.toman(data.available)}</dd></div>
          <div className="integ-metric"><dt>معادل</dt><dd>{fmt.int(Math.floor(data.available / data.price))}<small>درخواست</small></dd></div>
        </> : null}
      </dl>
      <p className="key-note">
        {paid
          ? <>هر درخواست موفق اتصال و CRM برابر {fmt.toman(data.price)} است. هر صفحه و بازه صوتی جدا حساب می‌شود و هزینه از دقیقه‌های خریداری‌شده با نرخ همان خرید کسر می‌شود. برای افزایش موجودی، <Link className="underline" to="/account#credit">اعتبار تحلیل بخرید</Link>.</>
          : data.mode === "paid" ? "قبلاً پرداخت شده و هزینه‌ای کسر نمی‌شود." : "درخواست‌های اتصال و CRM در حال حاضر رایگان هستند."}
      </p>
      <div className="integ-panel-foot">
        <Link className="pair-help-link" to="/help/api-pricing">راهنمای محاسبه و شارژ<Icon icon={arrowLeftIcon} className="h-4 w-4" aria-hidden="true" /></Link>
      </div>
    </div>
  </section>;
}

export default function Account({ section = "billing" }: { section?: AccountSection }) {
  const notify = useToast();
  const [limit] = useTablePageSize();
  const { session } = useAuth();
  const isAdmin = session?.role === "org_admin";

  const [kind, setKind] = useState<"asr" | "llm">("asr");
  const [balance, setBalance] = useState<Balance | null>(null);
  const [packages, setPackages] = useState<Package[]>([]);
  const [payingOrder, setPayingOrder] = useState<{ id: string; amount: number } | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [maxOperators, setMaxOperators] = useState<number | null>(null);
  const [keys, setKeys] = useState<ApiKey[]>([]);
  const [hooks, setHooks] = useState<Webhook[]>([]);
  const [hookNote, setHookNote] = useState<string | null>(null);
  const [logHookId, setLogHookId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [hookSecret, setHookSecret] = useState<string | null>(null);
  const [tenantIdCopied, setTenantIdCopied] = useState(false);
  const [subscription, setSubscription] = useState<SubscriptionInfo | null>(null);
  const [orders, setOrders] = useState<Array<{ id: string; number: string; kind: string; status: string; amount_toman: number; created_at: string }>>([]);
  const [params, setParams] = useSearchParams();
  const editingUserId = params.get("edit_user");
  function selectEditedUser(id: string | null) {
    const next = new URLSearchParams(params);
    if (id) next.set("edit_user", id);
    else next.delete("edit_user");
    setParams(next);
  }

  const orderOffset = offsetParam(params, "orders");
  const setOrderOffset = (value: number) => setParams(withOffset(params, "orders", value), { replace: true });
  const [orderTotal, setOrderTotal] = useState(0);
  const [userOffset, setUserOffset] = useTableOffset("user_offset");
  const [userTotal, setUserTotal] = useState(0);
  const [keyOffset, setKeyOffset] = useTableOffset("key_offset");
  const [keyTotal, setKeyTotal] = useState(0);
  const [hookOffset, setHookOffset] = useTableOffset("hook_offset");
  const [hookTotal, setHookTotal] = useState(0);

  const [userForm, setUserForm] = useState(EMPTY_USER);
  const [userDialogOpen, setUserDialogOpen] = useState(false);
  const [userDialogBusy, setUserDialogBusy] = useState(false);
  const [userDialogError, setUserDialogError] = useState<string | null>(null);
  const [hookForm, setHookForm] = useState({ url: "", events: ["call.complete"] as string[] });

  async function reload() {
    setError(null);
    try {
      if (section === "billing") {
        const [balanceData, packagesData] = await Promise.all([
          request<Balance>("/v1/billing/balance"),
          request<Package[]>("/v1/billing/packages"),
        ]);
        setBalance(balanceData);
        setPackages(packagesData);
        if (isAdmin) {
          const [subscriptionData, orderData] = await Promise.all([
            request<SubscriptionInfo>("/v1/subscription"),
            request<Page<{ id: string; number: string; kind: string; status: string; amount_toman: number; created_at: string }>>(`/v1/orders?limit=${limit}&offset=${orderOffset}`),
          ]);
          setSubscription(subscriptionData);
          setOrders(orderData.items);
          setOrderTotal(orderData.total);
        }
      } else if (section === "users") {
        const [usersData, account] = await Promise.all([
          request<Page<User>>(`/v1/auth/users?limit=${limit}&offset=${userOffset}`),
          request<AccountInfo>("/v1/account"),
        ]);
        setUsers(usersData.items);
        setUserTotal(usersData.total);
        setMaxOperators(account.tenant.max_operators);
      } else if (section === "integrations") {
        const [keysData, hooksData] = await Promise.all([
          request<Page<ApiKey>>(`/v1/auth/api-keys?limit=${limit}&offset=${keyOffset}`),
          request<Page<Webhook>>(`/v1/webhooks?limit=${limit}&offset=${hookOffset}`),
        ]);
        setKeys(keysData.items);
        setKeyTotal(keysData.total);
        setHooks(hooksData.items);
        setHookTotal(hooksData.total);
      }
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void reload();
  }, [limit, hookOffset, isAdmin, keyOffset, orderOffset, section, userOffset]);

  useEffect(() => {
    if (!tenantIdCopied) return;
    const timer = window.setTimeout(() => setTenantIdCopied(false), 2500);
    return () => window.clearTimeout(timer);
  }, [tenantIdCopied]);

  async function copyTenantId() {
    const tenantId = session?.tenantId;
    if (!tenantId) return;
    try {
      await navigator.clipboard.writeText(tenantId);
      notify("شناسه سازمان کپی شد.");
      setTenantIdCopied(true);
    } catch {
      setError("کپی شناسه سازمان انجام نشد. شناسه را انتخاب و به‌صورت دستی کپی کنید.");
    }
  }

  async function createUser() {
    setUserDialogBusy(true);
    setUserDialogError(null);
    try {
      await request<User>("/v1/auth/users", {
        method: "POST",
        body: {
          ...userForm,
          mobile_number: userForm.mobile_number || null,
          extension: userForm.extension || null,
        },
      });
      setUserForm(EMPTY_USER);
      notify("کاربر به سازمان اضافه شد.");
      setUserDialogOpen(false);
      await reload();
    } catch (err) {
      setUserDialogError((err as Error).message);
    } finally {
      setUserDialogBusy(false);
    }
  }

  async function testHook(hook: Webhook) {
    try {
      const result = await request<WebhookTestResult>(`/v1/webhooks/${hook.id}/test`, { method: "POST" });
      notify(
        result.ok ? `آزمایش وبهوک موفق بود (${result.delivery.status_code ?? "—"}).`
          : result.delivery.error || "آزمایش وبهوک ناموفق بود. نشانی مقصد را بررسی کنید.",
        result.ok ? "success" : "error",
      );
    } catch (err) {
      setError((err as Error).message);
    }
  }

  async function rotateHook(hook: Webhook) {
    try {
      const rotated = await request<WebhookCreated>(`/v1/webhooks/${hook.id}/rotate-secret`, { method: "POST" });
      setHookSecret(rotated.secret);
      notify("کلید جدید وبهوک ایجاد شد.");
      setHookNote("کلید قبلی تا ۲۴ ساعت در هدر X-CBI-Signature-Previous هم امضا می‌شود.");
      await reload();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  async function toggleHook(hook: Webhook) {
    try {
      await request<Webhook>(`/v1/webhooks/${hook.id}`, { method: "PATCH", body: { active: !hook.active } });
      notify(hook.active ? "وبهوک غیرفعال شد." : "وبهوک فعال شد.");
      await reload();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  async function createHook(event: React.FormEvent) {
    event.preventDefault();
    try {
      const created = await request<WebhookCreated>("/v1/webhooks", {
        method: "POST",
        body: { url: hookForm.url, events: hookForm.events },
      });
      setHookSecret(created.secret);
      notify("وبهوک ایجاد شد.");
      setHookForm({ url: "", events: ["call.complete"] });
      await reload();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  if (loading && section !== "billing") return <Loading />;

  return (
    <div className="space-y-4">
      {section === "billing" ? <PageHeader title="اعتبار و اشتراک" description="اعتبار، پلن فعال و صورتحساب‌های سازمان" actions={<Link className="btn-ghost" to="/account/transactions">مشاهدهٔ تراکنش‌ها</Link>} /> : null}
      <ErrorBox message={error} />
      {section === "billing" && loading && !balance ? <Loading /> : null}

      {section === "billing" && balance ? <>
      {isAdmin && subscription ? <SubscriptionPanel subscription={subscription} onChanged={reload} onError={setError} /> : null}
      {isAdmin && <ApiCredit key={balance.toman} />}
      <div className="grid gap-4 md:grid-cols-3">
        <div className="card credit-card credit-balance">
          <h2 className="credit-title">اعتبار</h2>
          {(() => {
            const shares = usageShares(balance.expiring_seconds, balance.purchased_seconds);
            return <>
              <div className="credit-hero">
                <span className="credit-hero-icon" aria-hidden="true"><Icon icon={walletIcon} className="h-7 w-7" /></span>
                <div className="min-w-0">
                  <div className="credit-hero-label">موجودی فعلی</div>
                  <div className="credit-hero-amount">{fmt.toman(balance.toman)}</div>
                  <div className="credit-hero-minutes">{fmt.int(balance.minutes)} دقیقه باقی‌مانده</div>
                </div>
              </div>
              <div className={`credit-bar${shares.empty ? " is-empty" : ""}`} role="img" aria-label="سهم دقیقه‌های رایگان پلن و اعتبار پیش‌خریدی">
                <span className="credit-bar-plan" style={{ width: `${shares.plan}%` }} />
                <span className="credit-bar-paid" style={{ width: `${shares.purchased}%` }} />
              </div>
              {shares.empty ? <p className="credit-empty-hint">هنوز دقیقه‌ای ندارید؛ از کارت کناری شارژ کنید.</p> : null}
              <dl className="credit-legend">
                <div><dt><span className="credit-dot is-plan" aria-hidden="true" />دقیقه رایگان پلن</dt><dd>{fmt.minutes(balance.expiring_seconds)}{shares.empty ? null : <small>{fmt.digits(Math.round(shares.plan))}٪</small>}</dd></div>
                <div><dt><span className="credit-dot is-paid" aria-hidden="true" />اعتبار پیش‌خریدی</dt><dd>{fmt.minutes(balance.purchased_seconds)}{shares.empty ? null : <small>{fmt.digits(Math.round(shares.purchased))}٪</small>}</dd></div>
                <div className="credit-rate"><dt>نرخ هر دقیقه</dt><dd>{fmt.toman(balance.price_per_minute_toman)}</dd></div>
                {isAdmin && subscription ? <div className="credit-rate credit-tokens"><dt>توکن هوش مصنوعی</dt><dd>{subscription.llm_tokens_unlimited ? "نامحدود" : <>{fmt.int(subscription.llm_tokens_remaining ?? 0)}<small>{subscription.llm_tokens_topup_remaining ? `شامل ${fmt.int(subscription.llm_tokens_topup_remaining)} از بسته` : "باقی‌مانده"}</small></>}</dd></div> : null}
              </dl>
            </>;
          })()}
        </div>
        <div className="card credit-card md:col-span-2">
          <h2 id="credit" className="credit-title">شارژ اعتبار تحلیل</h2>
          {isAdmin ? (
            <>
              {subscription ? (
                <DocumentTabs
                  value={kind}
                  onChange={setKind}
                  label="نوع اعتبار"
                  align="start"
                  options={[
                    { value: "asr", label: "دقیقهٔ تحلیل گفتار" },
                    { value: "llm", label: "توکن هوش مصنوعی" },
                  ]}
                />
              ) : null}
              {kind === "llm" && subscription ? (
                subscription.llm_tokens_unlimited ? (
                  <p className="credit-empty-hint">پلن شما توکن هوش مصنوعی نامحدود دارد و نیازی به خرید بسته نیست.</p>
                ) : (
                  <TokenTopUp embedded onError={setError} />
                )
              ) : (
                <CreditTopUp packages={packages} pricePerMinute={balance.price_per_minute_toman} onError={setError} />
              )}
            </>
          ) : (
            <p className="text-sm text-slate-500">خرید اعتبار فقط برای مدیر سازمان در دسترس است.</p>
          )}
        </div>
      </div>


      </> : null}

      {section === "billing" && isAdmin ? (
        <div className="card space-y-3">
          <StoragePlanCheckout headingLevel="h2" />
          <Link className="btn-ghost text-sm" to="/help/storage-quota">راهنمای فضای ذخیره‌سازی</Link>
        </div>
      ) : null}

      {section === "billing" && isAdmin && orders.length ? (
        <>{payingOrder ? <OrderPaymentPanel orderId={payingOrder.id} amountToman={payingOrder.amount} onClose={() => setPayingOrder(null)} onError={setError} /> : null}<div className="card"><h2 className="mb-2 font-bold">سفارش‌ها و پرداخت‌ها</h2><table className="table"><thead><tr><th>شماره</th><th>نوع</th><th>وضعیت</th><th>مبلغ</th><th>زمان</th><th /></tr></thead><tbody>{orders.map((order) => <tr key={order.id}><td dir="ltr">{order.number}</td><td>{ORDER_KIND_LABELS[order.kind] ?? order.kind}</td><td>{ORDER_STATUS_LABELS[order.status] ?? order.status}</td><td>{fmt.toman(order.amount_toman)}</td><td>{fmt.dateTime(order.created_at)}</td><td>{["draft", "pending_payment"].includes(order.status) ? <button className="btn-ghost text-xs" onClick={() => setPayingOrder({ id: order.id, amount: order.amount_toman })}>پرداخت</button> : null}</td></tr>)}</tbody></table><Pagination page={Math.floor(orderOffset/limit)+1} hasPrevious={orderOffset>0} hasNext={orderOffset+limit<orderTotal} total={orderTotal} onPrevious={()=>setOrderOffset(Math.max(0,orderOffset-limit))} onNext={()=>setOrderOffset(orderOffset+limit)}/></div></>
      ) : null}

      {isAdmin && section !== "billing" ? (
        <>
          {section === "integrations" ? <>
          {session?.tenantId ? <section className="card integ-shell" aria-labelledby="org-identity-title">
            <header className="integ-head">
              <div className="integ-head-copy">
                <h2 id="org-identity-title" className="integ-title">شناسه سازمان</h2>
                <p className="integ-subtitle">برای اتصال CRM یا سامانه‌های بیرونی، این شناسه را در سامانهٔ مقصد ثبت کنید.</p>
              </div>
            </header>
            <div className="integ-body">
              <div className="integ-identity">
                <code className="integ-identity-code" dir="ltr" data-keep-latin-digits>{session.tenantId}</code>
                <button type="button" className="pair-copy" onClick={() => void copyTenantId()} aria-label={tenantIdCopied ? "شناسه سازمان کپی شد" : "کپی شناسه سازمان"}>
                  <Icon icon={tenantIdCopied ? checkIcon : clipboardIcon} className="h-4 w-4" aria-hidden="true" />
                </button>
                <span className="sr-only" role="status" aria-live="polite">{tenantIdCopied ? "شناسه سازمان کپی شد" : ""}</span>
              </div>
            </div>
          </section> : null}
          {isAdmin && <ApiCredit />}
          <ApiKeyManager keys={keys} reload={reload} />
          {keyTotal > limit || keyOffset > 0 ? <Pagination page={Math.floor(keyOffset/limit)+1} hasPrevious={keyOffset>0} hasNext={keyOffset+limit<keyTotal} total={keyTotal} onPrevious={()=>setKeyOffset(Math.max(0,keyOffset-limit))} onNext={()=>setKeyOffset(keyOffset+limit)}/> : null}
          </> : null}

          {section === "users" ? <>
          <div className="card">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="font-bold">کاربران</h2>
              <div className="flex items-center gap-3">
                {maxOperators == null ? null : (
                  <span className="field-hint !mt-0">
                    اپراتور {fmt.int(users.filter((user) => user.role === "operator").length)} از{" "}
                    {fmt.int(maxOperators)}
                  </span>
                )}
                <button className="btn" type="button" onClick={() => { setUserDialogError(null); setUserDialogOpen(true); }}>افزودن کاربر</button>
              </div>
            </div>
            <table className="table mb-3">
              <thead>
                <tr>
                  <th>ایمیل</th>
                  <th>نقش</th>
                  <th>موبایل</th>
                  <th>داخلی</th>
                  <th>ایجاد</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {users.map((user) => (
                  <tr key={user.id}>
                    <td dir="ltr">{user.email}</td>
                    <td>{user.is_primary_admin ? "مدیر اصلی سازمان" : ROLE_LABELS[user.role] ?? user.role}</td>
                    <td dir="ltr">{user.mobile_number ? fmt.digits(user.mobile_number) : "—"}</td>
                    <td dir="ltr">{user.extension ? fmt.digits(user.extension) : "—"}</td>
                    <td>{fmt.date(user.created_at)}</td>
                    <td>
                      {user.id === session?.userId ? null : (
                        <>
                        <button className="btn-ghost" type="button" onClick={() => selectEditedUser(user.id)}>
                          ویرایش
                        </button>
                        <button
                          className="btn-danger"
                          disabled={user.is_primary_admin}
                          onClick={async () => {
                            await request<void>(`/v1/auth/users/${user.id}`, { method: "DELETE" });
                            notify("کاربر از سازمان حذف شد.");
                            await reload();
                          }}
                        >
                          حذف
                        </button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <Pagination page={Math.floor(userOffset/limit)+1} hasPrevious={userOffset>0} hasNext={userOffset+limit<userTotal} total={userTotal} onPrevious={()=>setUserOffset(Math.max(0,userOffset-limit))} onNext={()=>setUserOffset(userOffset+limit)}/>
          </div>
          </> : null}

          {section === "integrations" ? <>
          <div className="card integ-card integ-shell">
            <header className="integ-head">
              <div className="integ-head-copy">
                <h2 className="integ-title">وب‌هوک‌ها</h2>
                <ul className="integ-facts">
                  <li><Icon icon={webhookIcon} className="h-3.5 w-3.5" aria-hidden="true" />رویدادهای انتخاب‌شده با درخواست امضادار به آدرس‌های زیر ارسال می‌شود.</li>
                  <li><Icon icon={lockIcon} className="h-3.5 w-3.5" aria-hidden="true" />کلید امضا فقط یک‌بار نمایش داده می‌شود.</li>
                </ul>
              </div>
              <div className="integ-head-actions">
                <span className={`integ-status ${hooks.length ? "is-online" : "is-idle"}`}>
                  {hooks.length ? `${hookTotal} وب‌هوک` : "بدون وب‌هوک"}
                </span>
              </div>
            </header>
            <div className="integ-body">
              <section className="integ-block">
                <div className="integ-block-head">
                  <h3 className="integ-block-title">آدرس‌های ثبت‌شده <span className="integ-block-count">({hookTotal})</span></h3>
                </div>
                <div className="integ-block-body">
                  {hooks.length === 0 ? (
                    <div className="key-empty">
                      <img className="panel-empty__art" src={EMPTY_STATE_ART} alt="" aria-hidden="true" />
                      <strong>هنوز وب‌هوکی ثبت نشده است</strong>
                      <p>از فرم «وب‌هوک جدید» پایین همین بخش یک آدرس اضافه کنید.</p>
                    </div>
                  ) : (
                    <ul className="key-list">
                      {hooks.map((hook) => (
                        <li key={hook.id} className="key-row">
                          <span className="key-icon" aria-hidden="true"><Icon icon={webhookIcon} className="h-4 w-4" /></span>
                          <div className="key-body">
                            <div className="key-head">
                              <strong className="key-url" dir="ltr">{hook.url}</strong>
                              <span className={`key-state ${hook.active ? "is-on" : "is-off"}`}>
                                {hook.active ? "فعال" : hook.disabled_reason === "consecutive_failures" ? "غیرفعال (شکست پیاپی)" : "غیرفعال"}
                              </span>
                            </div>
                            <p className="key-meta">
                              <span>{hook.events.map((event) => EVENT_LABELS[event] ?? event).join("، ")}</span>
                            </p>
                            <div className="key-actions">
                              <button type="button" className="key-action" onClick={() => void testHook(hook)}>تست</button>
                              <button type="button" className="key-action" onClick={() => setLogHookId(logHookId === hook.id ? null : hook.id)}>لاگ</button>
                              <button type="button" className="key-action" onClick={() => void rotateHook(hook)}>چرخش کلید</button>
                              <button type="button" className="key-action" onClick={() => void toggleHook(hook)}>{hook.active ? "غیرفعال‌سازی" : "فعال‌سازی"}</button>
                              <button type="button" className="key-action is-danger" onClick={async () => {
                                await request<void>(`/v1/webhooks/${hook.id}`, { method: "DELETE" });
                                notify("وبهوک حذف شد.");
                                await reload();
                              }}>حذف</button>
                            </div>
                          </div>
                        </li>
                      ))}
                    </ul>
                  )}
                  {hookNote ? <p className="key-note">{hookNote}</p> : null}
                  {logHookId ? <WebhookDeliveries webhookId={logHookId} onClose={() => setLogHookId(null)} /> : null}
                  {hookTotal > limit || hookOffset > 0 ? <Pagination page={Math.floor(hookOffset/limit)+1} hasPrevious={hookOffset>0} hasNext={hookOffset+limit<hookTotal} total={hookTotal} onPrevious={()=>setHookOffset(Math.max(0,hookOffset-limit))} onNext={()=>setHookOffset(hookOffset+limit)}/> : null}
                </div>
              </section>
              <section className="integ-block">
                <div className="integ-block-head">
                  <h3 className="integ-block-title">وب‌هوک جدید</h3>
                </div>
                <div className="integ-block-body">
                  <form className="key-form key-form-flat" onSubmit={createHook}>
                    <label><span className="label">آدرس دریافت‌کننده</span><input className="input" dir="ltr" aria-label="آدرس وب‌هوک" placeholder="https://example.com/hook" value={hookForm.url} onChange={(event) => setHookForm({ ...hookForm, url: event.target.value })} required /></label>
                    <div className="key-field">
                      <h4>رویدادها</h4>
                      <div className="scope-grid">
                        {EVENTS.map((event) => {
                          const on = hookForm.events.includes(event);
                          return (
                            <div key={event} className={`scope-tile${on ? " is-on" : ""}`}>
                              <ToggleSwitch
                                dir="ltr"
                                checked={on}
                                onChange={(checked) =>
                                  setHookForm({
                                    ...hookForm,
                                    events: checked ? [...hookForm.events, event] : hookForm.events.filter((item) => item !== event),
                                  })
                                }
                                label={EVENT_LABELS[event] ?? event}
                              />
                            </div>
                          );
                        })}
                      </div>
                    </div>
                    <div className="key-form-foot">
                      <p>{hookForm.events.length === 0 ? "حداقل یک رویداد انتخاب کنید." : `${hookForm.events.length} رویداد انتخاب شده است.`}</p>
                      <button className="btn" disabled={hookForm.events.length === 0}>افزودن وب‌هوک</button>
                    </div>
                  </form>
                </div>
              </section>
            </div>

            {hookSecret ? (
              <div className="integ-modal" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setHookSecret(null); }}>
                <div className="integ-modal-card" role="dialog" aria-modal="true" aria-labelledby="hook-secret-title" dir="rtl">
                  <div className="integ-modal-head">
                    <div className="integ-modal-copy">
                      <div className="integ-modal-title-row">
                        <h2 id="hook-secret-title" className="integ-modal-title">کلید امضای وب‌هوک</h2>
                      </div>
                      <p className="integ-modal-sub">این کلید فقط یک‌بار نمایش داده می‌شود؛ اکنون آن را در سامانه مقصد ذخیره کنید.</p>
                    </div>
                    <button type="button" className="integ-modal-close" aria-label="بستن" autoFocus onClick={() => setHookSecret(null)}>
                      <Icon icon={xIcon} className="h-4 w-4" />
                    </button>
                  </div>
                  <div className="integ-modal-body">
                    <div className="integ-secret-block">
                      <div>
                        <p className="pair-label">کلید امضا</p>
                        <code dir="ltr">{hookSecret}</code>
                      </div>
                    </div>
                    <p className="integ-modal-sub" dir="ltr">X-CBI-Signature: sha256=HMAC(secret, "timestamp.body")</p>
                    <div className="integ-modal-foot">
                      <button type="button" className="btn" onClick={() => void navigator.clipboard.writeText(hookSecret)}>کپی کلید</button>
                      <button type="button" className="btn-ghost integ-modal-done" onClick={() => setHookSecret(null)}>بستن</button>
                    </div>
                  </div>
                </div>
              </div>
            ) : null}
          </div>
          </> : null}

        </>
      ) : null}
      {section === "users" && isAdmin && editingUserId && editingUserId !== session?.userId ? (
        <EditOrganizationUser
          key={editingUserId}
          userId={editingUserId}
          onClose={() => selectEditedUser(null)}
          onSaved={reload}
        />
      ) : null}
      <FormDialog open={userDialogOpen} wide title="افزودن کاربر" description="کاربر جدید با ایمیل و گذرواژهٔ موقت وارد پنل می‌شود." art={addUserArt} submitLabel="افزودن کاربر" busy={userDialogBusy} error={userDialogError} onClose={() => setUserDialogOpen(false)} onSubmit={() => void createUser()}>
        <label><span>ایمیل</span><input type="email" dir="ltr" value={userForm.email} onChange={(event) => setUserForm({ ...userForm, email: event.target.value })} required /></label>
        <div><label htmlFor="account-new-member-password"><span>گذرواژه (حداقل ۸ نویسه)</span></label><PasswordInput id="account-new-member-password" dir="ltr" value={userForm.password} onChange={(event) => setUserForm({ ...userForm, password: event.target.value })} minLength={8} required /></div>
        <label><span>نقش</span><select value={userForm.role} onChange={(event) => setUserForm({ ...userForm, role: event.target.value })}><option value="org_admin">مدیر سازمان</option><option value="operator">اپراتور</option><option value="viewer">بیننده</option></select></label>
        <PanelAccessEditor role={userForm.role} value={userForm.panel_permissions} disabled={userDialogBusy}
          onChange={panel_permissions => setUserForm({ ...userForm, panel_permissions })} />
        {userForm.role === "operator" ? <>
          <label><span>شماره موبایل اپراتور</span><input dir="ltr" inputMode="tel" value={userForm.mobile_number} onChange={(event) => setUserForm({ ...userForm, mobile_number: fmt.latinDigits(event.target.value) })} /></label>
          <OperatorExtensionInput value={userForm.extension} disabled={userDialogBusy}
            onChange={extension => setUserForm({ ...userForm, extension })} />
          <p>برای اپراتور حداقل یکی از شماره موبایل یا شماره داخلی لازم است. اپراتور فقط تماس‌هایی را می‌بیند که خودش یک سمت آن باشد.</p>
        </> : null}
      </FormDialog>
    </div>
  );
}
