import { useEffect, useState } from "react";
import { useToast } from "@cbi/web-shared/components/Toast";
import { fmt, request } from "../api";
import { isOperator, isOrgAdmin } from "../auth";
import { hasPanelAccess, type PanelSession } from "../lib/panelAccess";
import type { Contact, IranGeo } from "../types";
import addUserArt from "../assets/add-user.svg";
import FormDialog from "./FormDialog";

export function canCreateContact(session: PanelSession | null | undefined) {
  return hasPanelAccess(session, "contacts") && (isOrgAdmin(session?.role) || isOperator(session?.role));
}

interface ContactForm {
  name: string;
  phone_number: string;
  company: string;
  email: string;
  province: string;
  city: string;
  notes: string;
}

const EMPTY_FORM: ContactForm = { name: "", phone_number: "", company: "", email: "", province: "", city: "", notes: "" };

let geoCache: Promise<IranGeo> | null = null;

/** Provinces and cities come from the API once per page load (about 30 KB). */
function useIranGeo(): IranGeo | null {
  const [geo, setGeo] = useState<IranGeo | null>(null);
  useEffect(() => {
    geoCache ??= request<IranGeo>("/v1/contacts/geo");
    let active = true;
    geoCache.then((value) => active && setGeo(value)).catch(() => { geoCache = null; });
    return () => { active = false; };
  }, []);
  return geo;
}

interface Props {
  editing?: Contact | null;
  number?: string;
  onClose: () => void;
  onSaved: (contact: Contact) => void;
}

export default function ContactDialog({ editing, number = "", onClose, onSaved }: Props) {
  const notify = useToast();
  const [form, setForm] = useState<ContactForm>(() =>
    editing
      ? { name: editing.name, phone_number: editing.phone_number, company: editing.company ?? "", email: editing.email ?? "", province: editing.province ?? "", city: editing.city ?? "", notes: editing.notes ?? "" }
      : { ...EMPTY_FORM, phone_number: number },
  );
  const [formBusy, setFormBusy] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const geo = useIranGeo();
  const cities = geo?.provinces.find((province) => province.name === form.province)?.cities ?? [];

  async function save() {
    setFormBusy(true);
    setFormError(null);
    try {
      const body = {
        name: form.name,
        phone_number: fmt.latinDigits(form.phone_number),
        company: form.company.trim() || null,
        email: form.email.trim() || null,
        province: form.province || null,
        city: form.province ? form.city || null : null,
        notes: form.notes.trim() || null,
      };
      const saved = editing
        ? await request<Contact>(`/v1/contacts/${editing.id}`, { method: "PATCH", body })
        : await request<Contact>("/v1/contacts", { method: "POST", body });
      notify(editing ? "مخاطب به‌روزرسانی شد." : "مخاطب اضافه شد.");
      onClose();
      onSaved(saved);
    } catch (err) {
      setFormError((err as Error).message);
    } finally {
      setFormBusy(false);
    }
  }

  return (
    <FormDialog
      open
      title={editing ? "ویرایش مخاطب" : "افزودن مخاطب"}
      description="شماره به شکل 09121234567، +989121234567 یا با ارقام فارسی پذیرفته می‌شود."
      art={addUserArt}
      submitLabel={editing ? "ذخیره تغییرات" : "افزودن"}
      busy={formBusy}
      error={formError}
      onClose={onClose}
      onSubmit={() => void save()}
    >
      <label><span>نام یا عنوان</span><input className="input" value={form.name} maxLength={200} onChange={(event) => setForm({ ...form, name: event.target.value })} required autoFocus /></label>
      <label><span>شماره تلفن</span><input className="input" dir="ltr" inputMode="tel" value={form.phone_number} maxLength={30} onChange={(event) => setForm({ ...form, phone_number: fmt.latinDigits(event.target.value) })} required /></label>
      <div className="grid gap-[18px] sm:grid-cols-2">
        <label><span>شرکت</span><input className="input" value={form.company} maxLength={200} onChange={(event) => setForm({ ...form, company: event.target.value })} /></label>
        <label><span>ایمیل</span><input className="input" dir="ltr" type="email" value={form.email} maxLength={254} onChange={(event) => setForm({ ...form, email: event.target.value })} /></label>
      </div>
      <div className="grid gap-[18px] sm:grid-cols-2">
        <label>
          <span>استان</span>
          <select className="input" value={form.province} onChange={(event) => setForm({ ...form, province: event.target.value, city: "" })} disabled={!geo}>
            <option value="">{geo ? "انتخاب استان" : "در حال بارگذاری…"}</option>
            {geo?.provinces.map((province) => <option key={province.name} value={province.name}>{province.name}</option>)}
          </select>
        </label>
        <label>
          <span>شهر</span>
          <select className="input" value={form.city} onChange={(event) => setForm({ ...form, city: event.target.value })} disabled={!form.province}>
            <option value="">{form.province ? "انتخاب شهر" : "ابتدا استان را انتخاب کنید"}</option>
            {cities.map((city) => <option key={city} value={city}>{city}</option>)}
          </select>
        </label>
      </div>
      <label><span>توضیحات</span><textarea className="input" rows={3} value={form.notes} maxLength={2000} onChange={(event) => setForm({ ...form, notes: event.target.value })} /></label>
    </FormDialog>
  );
}
