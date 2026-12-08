import { useEffect, useState } from "react";
import { useToast } from "./Toast";
import { fmt, request } from "../api";
import { ErrorBox, Loading } from "./Widgets";

interface Template {
  event_key: string; title: string; values: string[];
  mode: "smsir" | "negin_template" | "negin_text";
  negin_template_index: number | null; message_text: string;
  template_id: number | null; parameters: Record<string, string>; enabled: boolean;
}
interface Delivery {
  id: string; event_key: string; mobile: string; status: string; attempts: number;
  last_error: string | null; created_at: string; sent_at: string | null;
}
interface Row { mode: Template["mode"]; negin_template_index: string; message_text: string; template_id: string; parameters: string; enabled: boolean }

const STATUS_LABELS: Record<string, string> = {
  pending: "در صف", sent: "ارسال شد", failed: "ناموفق", unknown: "نامشخص (پاسخ دریافت نشد)", skipped: "رد شد (قالب غیرفعال)",
};

function toRow(template: Template): Row {
  return {
    mode: template.mode,
    negin_template_index: template.negin_template_index?.toString() ?? "",
    message_text: template.message_text,
    template_id: template.template_id ? String(template.template_id) : "",
    parameters: Object.entries(template.parameters).map(([name, source]) => `${name}=${source}`).join("\n"),
    enabled: template.enabled,
  };
}

function parseParameters(text: string, allowed: string[]): Record<string, string> {
  const parameters = new Map<string, string>();
  for (const [index, line] of text.split("\n").entries()) {
    if (!line.trim()) continue;
    const parts = line.split("=").map((part) => part.trim());
    const [name, source] = parts;
    if (parts.length !== 2 || !/^[A-Za-z0-9_]{1,40}$/.test(name) || !/[A-Za-z0-9]/.test(name) || !allowed.includes(source)) {
      throw new Error(`خط ${fmt.int(index + 1)} را به شکل نام_پارامتر=مقدار بنویسید. از مقدارهای مجاز همین قالب استفاده کنید.`);
    }
    if (parameters.has(name)) throw new Error(`نام پارامتر در خط ${fmt.int(index + 1)} تکراری است.`);
    parameters.set(name, source);
  }
  if (parameters.size > 10) throw new Error("تعداد پارامترها را به حداکثر ۱۰ کاهش دهید.");
  return Object.fromEntries(parameters);
}

export default function SmsTemplateSettings() {
  const notify = useToast();
  const [templates, setTemplates] = useState<Template[] | null>(null);
  const [rows, setRows] = useState<Record<string, Row>>({});
  const [deliveries, setDeliveries] = useState<Delivery[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState("");
  const [testMobile, setTestMobile] = useState("");
  const [deliveryError, setDeliveryError] = useState<string | null>(null);
  const [loadingDeliveries, setLoadingDeliveries] = useState(false);

  async function refreshDeliveries() {
    setLoadingDeliveries(true);
    setDeliveryError(null);
    try {
      setDeliveries(await request<Delivery[]>("/v1/admin/sms/deliveries?limit=30"));
    } catch {
      setDeliveryError("گزارش پیامک‌ها دریافت نشد. دوباره تازه‌سازی کنید.");
    } finally {
      setLoadingDeliveries(false);
    }
  }

  async function loadTemplates() {
    setError(null);
    try {
      const list = await request<Template[]>("/v1/admin/sms/templates");
      setTemplates(list);
      setRows(Object.fromEntries(list.map((item) => [item.event_key, toRow(item)])));
    } catch {
      setError("قالب‌های پیامک دریافت نشدند. دوباره تلاش کنید.");
    }
  }

  useEffect(() => { void loadTemplates(); void refreshDeliveries(); }, []);

  function patch(key: string, value: Partial<Row>) {
    setRows((current) => ({ ...current, [key]: { ...current[key], ...value } }));
  }

  async function save(template: Template) {
    if (busy) return;
    const key = template.event_key;
    setBusy(key);
    try {
      const row = rows[key];
      const saved = await request<Template>(`/v1/admin/sms/templates/${key}`, {
        method: "PUT",
        body: {
          mode: row.mode,
          template_id: row.template_id ? Number(row.template_id) : null,
          negin_template_index: row.negin_template_index === "" ? null : Number(row.negin_template_index),
          message_text: row.message_text,
          parameters: row.mode === "negin_text" ? {} : parseParameters(row.parameters, template.values),
          enabled: row.enabled,
        },
      });
      setTemplates((current) => current?.map((item) => item.event_key === key ? saved : item) ?? current);
      patch(key, toRow(saved));
      notify("قالب ذخیره شد.");
    } catch (reason) { notify((reason as Error).message, "error"); } finally { setBusy(""); }
  }

  async function test(key: string) {
    if (busy || !testMobile) return;
    setBusy(key);
    try {
      await request(`/v1/admin/sms/templates/${key}/test`, { method: "POST", retry: false, body: { mobile: testMobile } });
      notify("سرویس پیامک، درخواست آزمایشی را پذیرفت.");
    } catch (reason) { notify((reason as Error).message, "error"); } finally { setBusy(""); }
  }

  if (!templates) return error ? <div className="space-y-3"><ErrorBox message={error}/>
    <button className="btn-ghost" type="button" onClick={() => void loadTemplates()}>تلاش دوباره</button></div> : <Loading/>;
  return <section className="card space-y-6" aria-labelledby="sms-templates-heading">
    <div className="space-y-2">
      <h2 id="sms-templates-heading" className="text-lg font-bold">قالب‌های پیامک رویدادها</h2>
      <p className="text-xs leading-6 text-slate-500">
        اطلاعات اتصال هر سرویس در بخش «تست سریع و پیامک» تنظیم می‌شود. در SMS.ir پارامتر را مانند <bdi dir="ltr">NAME=ORG</bdi> و در قالب نگین رایانه مانند <bdi dir="ltr">0=ORG</bdi> وارد کنید. در متن آزاد از متغیرهایی مانند <bdi dir="ltr">{"{ORG}"}</bdi> استفاده کنید.
      </p>
      <label className="block max-w-xs"><span className="label">شماره موبایل برای ارسال آزمایشی</span>
        <input className="input" type="tel" dir="ltr" placeholder="09121234567" value={testMobile} onChange={(e) => setTestMobile(fmt.latinDigits(e.target.value))}/>
      </label>
    </div>
    <div className="space-y-4">
      {templates.map((template) => {
        const row = rows[template.event_key];
        if (!row) return null;
        const configured = template.mode === "negin_text" ? Boolean(template.message_text)
          : template.mode === "negin_template" ? template.negin_template_index != null : Boolean(template.template_id);
        const dirty = JSON.stringify(row) !== JSON.stringify(toRow(template));
        return <form key={template.event_key} className="space-y-3 border border-slate-200 p-4"
          aria-label={template.title} onSubmit={(event) => { event.preventDefault(); void save(template); }}>
          <fieldset disabled={Boolean(busy)} className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="font-bold">{template.title}</h3>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={row.enabled} onChange={(e) => patch(template.event_key, { enabled: e.target.checked })}/>فعال</label>
          </div>
          <label><span className="label">روش ارسال</span>
            <select className="input" value={row.mode} onChange={(e) => patch(template.event_key, { mode: e.target.value as Row["mode"], parameters: "" })}>
              <option value="smsir">SMS.ir با قالب</option>
              <option value="negin_template">نگین رایانه با قالب</option>
              <option value="negin_text">نگین رایانه با متن آزاد</option>
            </select>
          </label>
          <div className="grid gap-3 md:grid-cols-2">
            {row.mode === "smsir" && <label><span className="label">شناسه قالب</span><input className="input" type="number" min={1} max={2000000000} required={row.enabled} dir="ltr" value={row.template_id} onChange={(e) => patch(template.event_key, { template_id: e.target.value })}/></label>}
            {row.mode === "negin_template" && <label><span className="label">اندیس قالب (از ۰)</span><input className="input" type="number" min={0} max={2000000000} required={row.enabled} dir="ltr" value={row.negin_template_index} onChange={(e) => patch(template.event_key, { negin_template_index: e.target.value })}/></label>}
            {row.mode === "negin_text" && <label><span className="label">متن پیام</span><textarea className="input" required={row.enabled} maxLength={1000} value={row.message_text} onChange={(e) => patch(template.event_key, { message_text: e.target.value })}/></label>}
            {row.mode !== "negin_text" && <label><span className="label">پارامترها</span><textarea className="input" dir="ltr" rows={Math.max(2, template.values.length)} value={row.parameters} onChange={(e) => patch(template.event_key, { parameters: e.target.value })}/></label>}
          </div>
          <p className="text-xs text-slate-500">مقدارهای مجاز: <bdi dir="ltr">{template.values.join("، ")}</bdi></p>
          <div className="flex flex-wrap gap-2">
            <button className="btn" disabled={!dirty}>{busy === template.event_key ? "در حال انجام…" : "ذخیره قالب"}</button>
            <button type="button" className="btn-ghost" disabled={!testMobile.trim() || !configured || dirty} onClick={() => void test(template.event_key)}>ارسال آزمایشی</button>
          </div>
          {dirty && <p className="field-hint">برای آزمایش این تغییرات، ابتدا قالب را ذخیره کنید.</p>}
          </fieldset>
        </form>;
      })}
    </div>
    <div className="space-y-3 border-t border-slate-200 pt-5">
      <div className="flex items-center justify-between"><h3 className="font-bold">آخرین ارسال‌ها</h3><button type="button" className="btn-ghost" disabled={loadingDeliveries} onClick={() => void refreshDeliveries()}>{loadingDeliveries ? "در حال دریافت…" : "تازه‌سازی"}</button></div>
      <ErrorBox message={deliveryError}/>
      {!deliveryError && !loadingDeliveries && deliveries.length === 0 ? <p className="text-sm text-slate-500">هنوز پیامکی ثبت نشده است.</p> : deliveries.length > 0 ?
        <div className="overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-right text-slate-500"><th className="p-2">رویداد</th><th className="p-2">گیرنده</th><th className="p-2">وضعیت</th><th className="p-2">تلاش</th><th className="p-2">خطا</th></tr></thead>
          <tbody>{deliveries.map((item) => <tr key={item.id} className="border-t border-slate-100">
            <td className="p-2">{templates.find((entry) => entry.event_key === item.event_key)?.title ?? item.event_key}</td>
            <td className="p-2" dir="ltr">{item.mobile}</td>
            <td className="p-2">{STATUS_LABELS[item.status] ?? item.status}</td>
            <td className="p-2">{item.attempts}</td>
            <td className="p-2 text-xs text-slate-500" dir="ltr">{item.last_error ?? ""}</td>
          </tr>)}</tbody></table></div> : null}
    </div>
  </section>;
}
