import { useEffect, useState } from "react";
import ToggleSwitch from "@cbi/web-shared/components/ToggleSwitch";
import { fmt } from "../api";
import { listLinks, type MessengerLink } from "../lib/messenger";
import type {
  DeliveryChannel,
  DeliveryConfig,
  DeliveryFormat,
  DeliveryPlatform,
  SendOn,
} from "../lib/scheduledReports";

const PLATFORMS: [DeliveryPlatform, string][] = [
  ["telegram", "تلگرام"],
  ["bale", "بله"],
  ["rubika", "روبیکا"],
  ["soroush", "سروش"],
];
const ROLES: { role: string; label: string }[] = [
  { role: "org_admin", label: "مدیر سازمان" },
  { role: "operator", label: "کارشناس" },
  { role: "viewer", label: "بازدیدکننده" },
];
const FORMATS: [DeliveryFormat, string, string][] = [
  ["pdf", "پی‌دی‌اف", "فایل کامل گزارش با نمودارها"],
  ["markdown", "خلاصهٔ متنی", "متن گزارش در پیام؛ مناسب گفتگوهایی که فایل نمی‌پذیرند"],
  ["xlsx", "اکسل", "جدول‌های گزارش برای ویرایش و تحلیل"],
];
const SEND_ON: [SendOn, string][] = [
  ["both", "هر دو"],
  ["success", "فقط موفق"],
  ["error", "فقط خطا"],
];
const platformLabel = (code: string) => PLATFORMS.find(([value]) => value === code)?.[1] ?? code;

/** A destination's identity, matching `channel_key()` in `services/report_delivery_config.py`. */
function key(channel: DeliveryChannel): string {
  return channel.kind === "link"
    ? `link:${channel.link_id}`
    : `role:${channel.platform}:${channel.role}`;
}

interface ReportDeliveryFieldsProps {
  value: DeliveryConfig;
  onChange: (next: DeliveryConfig) => void;
  // The dialog is unmounted while closed, so a failed link listing must not be cached forever.
  open: boolean;
}

/**
 * One switch and its explanation: the label block on the start edge, the switch on the end edge.
 *
 * Every toggle in this block is this row — the same `ToggleSwitch` the Jalase-Negar menu settings
 * use — instead of a bare checkbox, so a switch means "this is on" everywhere in the panel and the
 * browser's own checkbox styling never leaks into a Persian dialog.
 */
function SwitchRow({
  checked,
  onChange,
  label,
  hint,
  disabled,
}: {
  checked: boolean;
  onChange: (next: boolean) => void;
  label: string;
  hint?: string;
  disabled?: boolean;
}) {
  return (
    <div className="menu-toggle-item">
      <span className={`menu-toggle-label ${checked ? "" : "is-off"}`}>
        {label}
        {hint ? <small className="block text-slate-500">{hint}</small> : null}
      </span>
      <ToggleSwitch
        checked={checked}
        disabled={disabled}
        onChange={onChange}
        label={label}
        labelClassName="sr-only"
      />
    </div>
  );
}

/**
 * The messenger-delivery section of the report form.
 *
 * The channel picker is built from `GET /v1/messenger/links`, never from free text: the panel has
 * no raw `chat_id` to type (the server masks it), and a link that is later revoked simply stops
 * resolving — the report keeps running and the deliveries ledger shows nothing was sent.
 *
 * A `role` channel is offered per platform, because a role expands only to members who have a
 * linked chat *on that platform*; naming Telegram's "Organization admin" chat says nothing about Bale.
 */
export default function ReportDeliveryFields({ value, onChange, open }: ReportDeliveryFieldsProps) {
  const [links, setLinks] = useState<MessengerLink[] | null>(null);
  const [error, setError] = useState("");
  // Starts open when the report already delivers: a closed block cannot explain a missing message.
  const [expanded, setExpanded] = useState(value.channels.length > 0 || value.formats.length > 0);

  useEffect(() => {
    if (!open) return;
    let active = true;
    listLinks()
      .then(rows => { if (active) { setLinks(rows.filter(row => row.status === "linked")); setError(""); } })
      // A report can be saved with no messenger at all; a failed listing must not block the form.
      .catch(err => { if (active) { setLinks([]); setError((err as Error).message); } });
    return () => { active = false; };
  }, [open]);

  const linked = links ?? [];
  const platforms = PLATFORMS.filter(([code]) => linked.some(link => link.platform === code));
  const selected = new Set(value.channels.map(key));

  function toggleChannel(channel: DeliveryChannel) {
    const channelId = key(channel);
    const channels = selected.has(channelId)
      ? value.channels.filter(item => key(item) !== channelId)
      : [...value.channels, channel];
    onChange({ ...value, channels });
  }

  function toggleFormat(format: DeliveryFormat) {
    const formats = value.formats.includes(format)
      ? value.formats.filter(item => item !== format)
      : [...value.formats, format];
    onChange({ ...value, formats });
  }

  const incomplete = value.channels.length > 0 && value.formats.length === 0;
  const status = value.channels.length
    ? `${fmt.int(value.channels.length)} مقصد`
    : expanded
      ? "هیچ مقصدی انتخاب نشده"
      : "خاموش";
  return <><div className="border border-[var(--line)] px-4 py-3">
    <div className="flex items-center justify-between gap-3">
      <span className={`menu-toggle-label ${expanded ? "" : "is-off"}`}>
        ارسال به پیام‌رسان
        <small className="block font-normal text-slate-500">{status}</small>
      </span>
      {/* The switch is the whole block: off clears the destinations, on opens the picker. */}
      <ToggleSwitch
        checked={expanded}
        onChange={next => {
          setExpanded(next);
          if (!next) onChange({ ...value, channels: [] });
        }}
        label="ارسال به پیام‌رسان"
        labelClassName="sr-only"
      />
    </div>
    {expanded ? <div className="mt-4 grid gap-4 text-sm font-normal">
      <p className="text-xs leading-6 text-slate-500">گزارش پس از هر اجرا به گفتگوهای انتخاب‌شده فرستاده می‌شود. برای اتصال گفتگو، در «تنظیمات حساب» تب «ربات‌های پیام‌رسان» را باز کنید.</p>
      <ErrorLine message={error} />
      {links === null ? <p className="text-xs text-slate-500" role="status">در حال خواندن گفتگوهای متصل…</p> : null}
      {links !== null && !linked.length && !error ? <p className="text-xs leading-6 text-slate-500">هنوز گفتگویی متصل نیست. می‌توانید گیرندگان را بر اساس نقش هم انتخاب کنید.</p> : null}
      {linked.length ? <div className="grid gap-1">
        <span className="text-xs font-semibold text-slate-600">گفتگوهای متصل</span>
        {linked.map(link => {
          const channel: DeliveryChannel = { kind: "link", link_id: link.id, label: null };
          return <SwitchRow
            key={link.id}
            checked={selected.has(key(channel))}
            onChange={() => toggleChannel(channel)}
            label={[link.title?.trim(), platformLabel(link.platform), link.chat_id_masked, link.bot_label]
              .filter(Boolean)
              .join(" · ")}
          />;
        })}
      </div> : null}
      {platforms.length ? <div className="grid gap-1">
        <span className="text-xs font-semibold text-slate-600">گیرندگان بر اساس نقش</span>
        <p className="-mt-1 text-xs leading-6 text-slate-500">هر عضو نقش که گفتگوی متصل روی همان پیام‌رسان داشته باشد، در زمان اجرا گزارش را می‌گیرد.</p>
        {platforms.map(([code, label]) => <div key={code}>
          <p className="mt-2 text-xs font-semibold text-slate-600">{label}</p>
          {ROLES.map(({ role, label: roleLabel }) => {
            const channel: DeliveryChannel = { kind: "role", platform: code, role: role as "org_admin" | "operator" | "viewer" };
            return <SwitchRow
              key={role}
              checked={selected.has(key(channel))}
              onChange={() => toggleChannel(channel)}
              label={roleLabel}
            />;
          })}
        </div>)}
      </div> : null}
      <div className="grid gap-1">
        <span className="text-xs font-semibold text-slate-600">قالب خروجی</span>
        {FORMATS.map(([format, label, hint]) => <SwitchRow
          key={format}
          checked={value.formats.includes(format)}
          onChange={() => toggleFormat(format)}
          label={label}
          hint={hint}
        />)}
      </div>
      <div className="grid gap-[18px] sm:grid-cols-2">
        <label><span className="font-normal">شرط ارسال</span>
          <select className="input" value={value.send_on} onChange={event => onChange({ ...value, send_on: event.target.value as SendOn })}>
            {SEND_ON.map(([code, label]) => <option key={code} value={code}>{label}</option>)}
          </select>
        </label>
        <label><span className="font-normal">ساعت ارسال خلاصهٔ خطا</span>
          <select className="input" value={value.send_hour ?? ""} onChange={event => onChange({ ...value, send_hour: event.target.value === "" ? null : Number(event.target.value) })}>
            <option value="">بلافاصله</option>
            {Array.from({ length: 24 }, (_, hour) => <option key={hour} value={hour}>{fmt.int(hour)}:۰۰</option>)}
          </select>
        </label>
      </div>
      <p className="text-xs leading-6 text-slate-500">گزارش موفق همان لحظهٔ ساخت ارسال می‌شود؛ ساعت انتخابی فقط برای خلاصهٔ خطاست.</p>
      <SwitchRow
        checked={value.digest_on_failure}
        onChange={next => onChange({ ...value, digest_on_failure: next })}
        label="در صورت شکست ساخت، یک خلاصهٔ خطا بفرست"
      />
      {incomplete ? <p className="text-xs text-rose-700" role="alert">حداقل یک قالب خروجی انتخاب کنید؛ بدون قالب چیزی ارسال نمی‌شود.</p> : null}
    </div> : null}
  </div>
  <div className="border border-[var(--line)] px-4 py-3">
      <SwitchRow
        checked={value.sms_to_admins ?? false}
        onChange={sms_to_admins => onChange({ ...value, sms_to_admins })}
        label="ارسال پیامک به مدیران سازمان"
        hint="پس از آماده شدن گزارش، مدیران دارای شمارهٔ موبایل لینک عمومی گزارش را دریافت می‌کنند."
      />
  </div></>;
}

function ErrorLine({ message }: { message: string }) {
  return message ? <p className="text-xs text-rose-700" role="alert">{message}</p> : null;
}
