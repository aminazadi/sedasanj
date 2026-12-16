import ApiPricing from "../components/ApiPricing";
import { useToast } from "../components/Toast";
import { SectionNav, useSection } from "../components/SectionNav";
import { useEffect, useState } from "react";
import ToggleSwitch from "@cbi/web-shared/components/ToggleSwitch";
import { fmt, request } from "../api";
import { ErrorBox, Loading } from "../components/Widgets";

interface Settings { installation_initial_toman:number; installation_reinstall_toman:number; installation_dedicated_toman:number; renewal_lead_days:number; terms_version:string; terms_url:string; tax_percent:number; automatic_discounts_enabled:boolean; grace_days:number; payment_window_days:number; order_ttl_days:number; renewal_price_policy:"keep"|"latest"; max_order_toman:number; credit_min_minutes:number; credit_max_minutes:number; credit_presets:string; featured_plan_code:string; default_price_per_minute_toman:number }

const SECTIONS = [
  ["pricing", "قیمت و هزینه"], ["renewal", "تمدید و پرداخت"], ["credit", "شارژ"], ["site", "سایت و قوانین"],
] as const;
const NUMERIC_GROUPS = {
  pricing: ["installation_initial_toman", "installation_reinstall_toman", "installation_dedicated_toman", "tax_percent"],
  renewal: ["renewal_lead_days", "grace_days", "payment_window_days", "order_ttl_days", "max_order_toman"],
  credit: ["credit_min_minutes", "credit_max_minutes", "default_price_per_minute_toman"],
  site: [],
};

export default function CommerceSettings(){
  const tab = useSection(SECTIONS) as keyof typeof NUMERIC_GROUPS;
  const[value,setValue]=useState<Settings|null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const notify = useToast();
  useEffect(()=>{request<Settings>("/v1/admin/commerce/settings").then(setValue).catch(reason=>setLoadError(reason.message));},[]);
  if(!value)return loadError ?<ErrorBox message={loadError}/>:<Loading/>;
  async function save(event:React.FormEvent){event.preventDefault();

    if (!value) return;
    if (!/^[a-z0-9_]{0,32}$/.test(value.featured_plan_code)) {
      notify("در بخش «سایت و قوانین»، کد پلن را با حروف کوچک انگلیسی، عدد یا زیرخط وارد کنید.", "error");
      return;
    }
    if (value.credit_presets && !/^[0-9]+(,[0-9]+){0,7}$/.test(value.credit_presets)) {
      notify("در بخش «شارژ»، حداکثر هشت مقدار را با ویرگول انگلیسی جدا کنید.", "error");
      return;
    }
    try{const body:Record<string,unknown>={...value};delete body.gateway_enabled;delete body.zarinpal_sandbox;delete body.merchant_id_configured;delete body.merchant_id_hint;setValue(await request<Settings>("/v1/admin/commerce/settings",{method:"PATCH",body}));notify("تنظیمات ذخیره شد.");}catch(reason){notify((reason as Error).message, "error");}}
  const numericKeys = [['installation_initial_toman','هزینه نصب اولیه'],['installation_reinstall_toman','هزینه نصب مجدد'],['installation_dedicated_toman','هزینه استقرار اختصاصی'],['renewal_lead_days','روزهای پیش‌هشدار تمدید'],['tax_percent','درصد مالیات'],['grace_days','روزهای مهلت تمدید پس از سررسید'],['payment_window_days','مهلت پرداخت ثبت‌نام پولی (روز)'],['order_ttl_days','انقضای سفارش پرداخت‌نشده (روز)'],['max_order_toman','سقف مبلغ هر سفارش (تومان)'],['credit_min_minutes','حداقل دقیقهٔ شارژ'],['credit_max_minutes','حداکثر دقیقهٔ شارژ'],['default_price_per_minute_toman','نرخ پیش‌فرض هر دقیقه بدون اشتراک (تومان)']] as const;
  return <><form className="w-full min-w-0 space-y-4" onSubmit={save}><div><h1 className="text-2xl font-bold">تنظیمات تجاری</h1><p className="mt-1 text-sm text-slate-500">مبالغ داخلی تومان هستند و تبدیل به ریال هنگام شروع پرداخت انجام می‌شود.</p></div><SectionNav sections={SECTIONS} active={tab}/><ErrorBox message={loadError}/><section className="card grid gap-3 md:grid-cols-2"><p className="md:col-span-2 text-sm text-slate-500">درگاه‌های پرداخت (زرین‌پال، زیبال، سپ، به‌پرداخت) از صفحه‌ی <a className="font-bold underline" href="/payment-gateways">درگاه‌های پرداخت</a> مدیریت می‌شوند.</p>{numericKeys.filter(([key]) => (NUMERIC_GROUPS[tab] as readonly string[]).includes(key)).map(([key,label])=><div key={key}><label className="label">{label}</label><input className="input" inputMode="numeric" value={fmt.digits(value[key])} onChange={event=>setValue({...value,[key]:Number(fmt.latinDigits(event.target.value))})}/></div>)}<div hidden={tab !== "site"}><label className="label">نسخه قوانین</label><input className="input" dir="ltr" value={value.terms_version} onChange={event=>setValue({...value,terms_version:event.target.value})}/></div><div hidden={tab !== "site"}><label className="label">لینک قوانین</label><input className="input" dir="ltr" value={value.terms_url} onChange={event=>setValue({...value,terms_url:event.target.value})}/></div><div hidden={tab !== "renewal"}><label className="label">سیاست قیمت تمدید</label><select className="input" value={value.renewal_price_policy} onChange={event=>setValue({...value,renewal_price_policy:event.target.value as Settings["renewal_price_policy"]})}><option value="keep">حفظ قیمت نسخهٔ خریداری‌شده</option><option value="latest">آخرین نسخهٔ منتشرشده</option></select></div><div hidden={tab !== "site"}><label className="label">کد پلن ویژه در صفحهٔ اصلی</label><input className="input" dir="ltr" pattern={tab === "site" ? "[a-z0-9_]{0,32}" : undefined} value={value.featured_plan_code} onChange={event=>setValue({...value,featured_plan_code:event.target.value.trim()})}/></div><div hidden={tab !== "credit"}><label className="label">مقادیر پیشنهادی شارژ (دقیقه، با ویرگول)</label><input className="input" dir="ltr" pattern={tab === "credit" ? "[0-9]+(,[0-9]+){0,7}" : undefined} value={value.credit_presets} onChange={event=>setValue({...value,credit_presets:fmt.latinDigits(event.target.value).replace(/\s/g,"")})}/></div><div hidden={tab !== "pricing"}><ToggleSwitch checked={value.automatic_discounts_enabled} onChange={checked=>setValue({...value,automatic_discounts_enabled:checked})} label="تخفیف خودکار فعال باشد"/></div><div className="flex gap-2 md:col-span-2"><button className="btn">ذخیره</button><button type="button" className="btn-ghost" onClick={async()=>{try{const result=await request<{ok:boolean;mode:string}>("/v1/admin/commerce/settings/test",{method:"POST"});notify(`تنظیمات درگاه معتبر است (${result.mode}).`);}catch(reason){notify((reason as Error).message, "error");}}}>آزمایش تنظیمات</button></div></section></form>{tab === "pricing" && <ApiPricing />}</>;
}
